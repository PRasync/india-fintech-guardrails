#!/usr/bin/env python3
"""Watch official regulatory pages and open a GitHub issue for each relevant new item.

No model is involved: items are matched to rule areas by keyword (catalog/watch.json).
State lives in GitHub issues, not in commits: an item is "known" if its URL appears in
the body of any issue labelled regulatory-change or regwatch-baseline. That keeps the
job working when main is protected.

  python3 tools/regwatch.py                  # dry run: print what would be opened
  python3 tools/regwatch.py --create-issues  # open issues (needs gh and GH_TOKEN)
  python3 tools/regwatch.py --seed           # first run: record every current item in one
                                             # baseline issue, open nothing else
"""
import argparse
import datetime as dt
import email.utils
import html
import json
import re
import subprocess
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urljoin

REPO = Path(__file__).resolve().parent.parent
UA = "india-fintech-guardrails-regwatch/1.0 (+https://github.com/PRasync/india-fintech-guardrails)"
LABEL_ITEM, LABEL_BASE = "regulatory-change", "regwatch-baseline"


def fetch(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 (fixed official URLs from config)
        return r.read().decode("utf-8", "replace")


def parse_date(text):
    if not text:
        return None
    try:
        d = email.utils.parsedate_to_datetime(text.strip())
    except (TypeError, ValueError):
        return None
    return d if d.tzinfo else d.replace(tzinfo=dt.timezone(dt.timedelta(hours=5, minutes=30)))  # RBI omits the zone; it is IST


def parse_rss(text):
    root = ET.fromstring(text.lstrip("﻿").strip())
    items = []
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        link = html.unescape((it.findtext("link") or "").strip())
        if title and link:
            items.append({"title": " ".join(title.split()), "url": link, "published": parse_date(it.findtext("pubDate"))})
    return items


A_TAG = re.compile(r"<a\b[^>]*\bhref\s*=\s*[\"']([^\"'#]+)[\"'][^>]*>(.*?)</a>", re.I | re.S)


def parse_html_links(text, base):
    items, seen = [], set()
    for href, inner in A_TAG.findall(text):
        title = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", inner)).split())
        url = urljoin(base, html.unescape(href.strip()))
        if len(title) < 12 or url in seen or url.startswith(("javascript:", "mailto:")):
            continue
        seen.add(url)
        items.append({"title": title, "url": url, "published": None})
    return items


def compile_topics(cfg):
    return [(t["area"], [(term, re.compile(term if "\\" in term else re.escape(term), re.I)) for term in t["terms"]])
            for t in cfg["topics"]]


def classify(title, topics, cfg):
    hits = {}
    for area, terms in topics:
        found = [term.replace("\\b", "") for term, rx in terms if rx.search(title)]
        if found:
            hits[area] = found
    if not hits:
        return None
    oos = any(x.lower() in title.lower() for x in cfg.get("out_of_scope", []))
    override = any(x.lower() in title.lower() for x in cfg.get("in_scope_override", []))
    return None if oos and not override else hits


def collect(cfg, now=None, fetcher=fetch, log=print):
    now = now or dt.datetime.now(dt.timezone.utc)
    cutoff = now - dt.timedelta(days=cfg.get("max_age_days", 14))
    topics, out = compile_topics(cfg), []
    for feed in cfg["feeds"]:
        try:
            text = fetcher(feed["url"])
            items = parse_rss(text) if feed["kind"] == "rss" else parse_html_links(text, feed["url"])
        except Exception as e:  # one broken page must not stop the others
            log(f"WARN {feed['id']}: {type(e).__name__}: {e}")
            continue
        kept = 0
        for it in items:
            if it["published"] and it["published"] < cutoff:
                continue
            hits = classify(it["title"], topics, cfg)
            if hits:
                out.append({**it, "feed": feed["id"], "issuer": feed["issuer"], "areas": hits})
                kept += 1
        log(f"{feed['id']}: {len(items)} items, {kept} relevant")
    return out


def known_urls():
    urls = set()
    for label in (LABEL_ITEM, LABEL_BASE):
        res = subprocess.run(["gh", "issue", "list", "--label", label, "--state", "all", "--limit", "1000",
                              "--json", "body"], capture_output=True, text=True, check=True)
        for issue in json.loads(res.stdout or "[]"):
            urls.update(re.findall(r"https?://[^\s)>\]]+", issue.get("body") or ""))
    return urls


def issue_body(it):
    areas = "\n".join(f"- {a}: matched {', '.join(t)}" for a, t in it["areas"].items())
    pub = it["published"].strftime("%d %b %Y") if it["published"] else "not given"
    return f"""**{it['issuer']}** · {it['feed']} · published {pub}

**{it['title']}**

{it['url']}

### Possibly affects
{areas}

### Triage
- [ ] Read the instrument on the official site.
- [ ] In scope? (NBFCs, commercial banks, LSPs, vendors; lending, data, cyber, audit, AI, UPI.) If not, close as out of scope.
- [ ] Which rules change? Note rule ids, paragraphs and dates. Is a new source needed in `catalog/sources.json`?
- [ ] Add `agent-ready` to have Claude draft the change as a pull request, or make it by hand.

_Opened by `tools/regwatch.py`. Keyword match only, so expect some noise._
"""


def gh_issue(title, body, labels):
    args = ["gh", "issue", "create", "--title", title[:250], "--body", body]
    for l in labels:
        args += ["--label", l]
    subprocess.run(args, check=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--create-issues", action="store_true")
    ap.add_argument("--seed", action="store_true")
    ap.add_argument("--config", default=str(REPO / "catalog" / "watch.json"))
    a = ap.parse_args(argv)
    cfg = json.loads(Path(a.config).read_text(encoding="utf-8"))
    items = collect(cfg)
    known = known_urls() if (a.create_issues or a.seed) else set()
    new = [it for it in items if it["url"] not in known]
    if a.seed:
        lines = "\n".join(f"- {it['issuer']}: {it['title']} {it['url']}" for it in new)
        gh_issue(f"Regulatory watch baseline ({dt.date.today().isoformat()})",
                 "Items that existed when the watch started. Recorded so they are not opened again.\n\n" + lines,
                 [LABEL_BASE])
        print(f"seeded {len(new)} items")
        return 0
    for it in new:
        title = f"[{it['issuer']}] {it['title']}"
        if a.create_issues:
            gh_issue(title, issue_body(it), [LABEL_ITEM, "needs-triage"])
        print(("opened: " if a.create_issues else "would open: ") + title)
    print(f"{len(new)} new relevant item(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
