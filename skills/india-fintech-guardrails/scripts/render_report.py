#!/usr/bin/env python3
"""Render a compliance check report (HTML + Markdown) from scan findings.

Usage:
  python3 render_report.py guardrails-findings.json [--review guardrails-review.json] [--out compliance-report]

Writes <out>.html (self-contained) and <out>.md.

review.json (written by the agent after triage) — all keys optional:
{
  "project": "QuickLoan API",
  "reviewer": "Claude + india-fintech-guardrails",
  "summary": "Two or three plain sentences for the top of the report.",
  "verdicts": {"F-1a2b3c4d": {"verdict": "confirmed|false_positive|needs_info", "note": "...", "fix": "..."}},
  "manual_findings": [
    {"rule": "DL-14", "kind": "bad|good|verify", "severity": "MEDIUM", "note": "...", "file": null, "line": null}
  ]
}
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEV = ["BLOCKER", "HIGH", "MEDIUM", "LOW", "INFO"]
WEIGHT = {"BLOCKER": 20, "HIGH": 8, "MEDIUM": 3, "LOW": 1, "INFO": 0}
AREA = {"lending": "Digital lending", "data": "Data & privacy", "cyber": "Cyber & tech risk",
        "audit": "Audit & logging", "ai": "AI, models & agents", "npci": "NPCI / UPI"}
STATUS_LABEL = {"binding": "Binding", "guidance": "RBI guidance", "voluntary": "Voluntary",
                "upcoming": "Upcoming", "watch": "Watch", "background": "Background"}
E = html.escape


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def cite(rule, sources):
    parts = []
    for s in rule["sources"]:
        src = sources.get(s["src"], {})
        para = s["para"]
        para = s.get("para_label") or (f"para {para}" if para[:1].isdigit() else para)
        parts.append({"short": src.get("short", s["src"]), "para": para, "url": src.get("url", "")})
    return parts


def build(findings, review, cat):
    rules = {r["id"]: r for r in cat["rules"]}
    sources = cat["sources"]
    verdicts = review.get("verdicts", {})
    bad, good, verify, dropped = {}, {}, {}, 0

    def add(bucket, rid, item):
        g = bucket.setdefault(rid, {"rule": rules[rid], "items": [], "severity": "INFO", "confirmed": False})
        g["items"].append(item)
        if item.get("severity") in SEV and SEV.index(item["severity"]) < SEV.index(g["severity"]):
            g["severity"] = item["severity"]
        if item.get("verdict") == "confirmed":
            g["confirmed"] = True

    for f in findings["findings"]:
        v = verdicts.get(f["id"], {})
        verdict = v.get("verdict", "unreviewed")
        item = dict(f, verdict=verdict, note=v.get("note"), fix_override=v.get("fix"))
        if verdict == "false_positive":
            dropped += 1
            continue
        if f["kind"] == "good":
            add(good, f["rule"], item)
        elif verdict == "confirmed" or (verdict == "unreviewed" and f["confidence"] in ("high", "medium")):
            add(bad, f["rule"], item)
        else:
            add(verify, f["rule"], item)

    manual_rules = set()
    for m in review.get("manual_findings", []):
        rid = m["rule"]
        if rid not in rules:
            continue
        manual_rules.add(rid)
        r = rules[rid]
        item = {"id": "M-" + rid, "rule": rid, "kind": m.get("kind", "verify"), "severity": m.get("severity", r["severity"]),
                "confidence": "reviewer", "file": m.get("file"), "line": m.get("line"), "snippet": None,
                # the note IS the message for a manual finding; setting both printed it twice
                "message": m.get("note", ""), "verdict": "confirmed" if m.get("kind") == "bad" else "manual", "note": None,
                "fix_override": m.get("fix")}
        target = {"bad": bad, "good": good}.get(m.get("kind"), verify)
        add(target, rid, item)

    for rid in findings.get("manual_checks", []):
        if rid in manual_rules or rid in bad or rid in good or rid in verify:
            continue
        r = rules[rid]
        add(verify, rid, {"id": "P-" + rid, "rule": rid, "kind": "verify", "severity": r["severity"], "confidence": "process",
                          "file": None, "line": None, "snippet": None, "verdict": "process",
                          "message": "Not checkable from code. Confirm with the owner or evidence.", "note": None, "fix_override": None})

    def gkey(g):
        return (SEV.index(g["severity"]), not g["confirmed"], -len(g["items"]))

    bad_groups = sorted(bad.values(), key=gkey)
    good_groups = sorted(good.values(), key=lambda g: g["rule"]["id"])
    verify_groups = sorted(verify.values(), key=gkey)
    penalty = sum(WEIGHT[g["severity"]] for g in bad_groups if g["rule"]["status"] in ("binding", "guidance", "upcoming"))
    score = round(100 * 50 / (50 + penalty))
    band = "Low risk" if score >= 85 else "Needs work" if score >= 60 else "High risk"
    if any(g["severity"] == "BLOCKER" for g in bad_groups):
        band = "High risk"
    counts = {s: sum(1 for g in bad_groups if g["severity"] == s) for s in SEV}

    today = dt.date.today().isoformat()
    used = set()
    for g in bad_groups + good_groups + verify_groups:
        for s in g["rule"]["sources"]:
            used.add(s["src"])
    deadlines = []
    for k in sorted(used):
        s = sources[k]
        eff = s.get("effective")
        if eff and eff > today:
            deadlines.append({"date": eff, "what": s["short"], "note": s.get("effective_note", "")})
    deadlines.sort(key=lambda x: x["date"])
    return {
        "bad": bad_groups, "good": good_groups, "verify": verify_groups, "dropped": dropped,
        "score": score, "band": band, "counts": counts, "top": bad_groups[:5], "deadlines": deadlines,
        "used_sources": [dict(sources[k], key=k) for k in sorted(used)], "sources": sources,
    }


def loc(i):
    if not i.get("file"):
        return "repo-wide"
    return f"{i['file']}:{i['line']}" if i.get("line") else i["file"]


# ---------------- Markdown ----------------
def to_md(meta, d, findings, cat):
    L = []
    L.append(f"# Compliance check — {meta['project']}")
    L.append(f"_india-fintech-guardrails v{cat['version']} · rules verified {cat['verified']} · generated {meta['date']}_\n")
    L.append(f"**Guardrail score: {d['score']}/100 ({d['band']})** — heuristic, not a compliance rating.  ")
    L.append("Issues by rule: " + ", ".join(f"{k} {v}" for k, v in d["counts"].items() if v) + f" · Good: {len(d['good'])} · To verify: {len(d['verify'])}\n")
    if meta.get("summary"):
        L.append(meta["summary"] + "\n")
    L.append("## Top fixes required")
    for n, g in enumerate(d["top"], 1):
        r = g["rule"]
        fix = next((i["fix_override"] for i in g["items"] if i.get("fix_override")), r["fix"])
        c = "; ".join(f"{x['short']} {x['para']}" for x in cite(r, d["sources"]))
        L.append(f"{n}. **[{g['severity']}] {r['id']} {r['title']}** — {fix}  \n   _Where:_ {', '.join(loc(i) for i in g['items'][:3])}{' …' if len(g['items']) > 3 else ''}  \n   _Source:_ {c}")
    if not d["top"]:
        L.append("No issues found by these checks.")
    L.append("\n## What's good")
    for g in d["good"]:
        L.append(f"- **{g['rule']['id']} {g['rule']['title']}** — {g['items'][0]['message']} ({loc(g['items'][0])})")
    if not d["good"]:
        L.append("- Nothing positive detected automatically.")
    L.append("\n## What's bad")
    for area, label in AREA.items():
        gs = [g for g in d["bad"] if g["rule"]["area"] == area]
        if not gs:
            continue
        L.append(f"\n### {label}")
        for g in gs:
            r = g["rule"]
            L.append(f"- **[{g['severity']}] {r['id']} {r['title']}** ({STATUS_LABEL.get(r['status'], r['status'])})")
            for i in g["items"][:6]:
                note = f" — {i['note']}" if i.get("note") else ""
                snip = f" `{i['snippet']}`" if i.get("snippet") else ""
                L.append(f"  - {loc(i)}: {i['message']}{snip}{note}")
    L.append("\n## Verify with a human")
    for g in d["verify"]:
        r = g["rule"]
        i = g["items"][0]
        what = i.get("note") or (r["requirement"] if i.get("verdict") == "process" else i["message"])
        L.append(f"- **{r['id']} {r['title']}** ({STATUS_LABEL.get(r['status'], r['status'])}) — {what}")
    if d["deadlines"]:
        L.append("\n## Dates ahead")
        for x in d["deadlines"]:
            L.append(f"- **{x['date']}** — {x['what']}. {x['note']}")
    L.append("\n## Sources")
    for s in d["used_sources"]:
        L.append(f"- {s['name']} ({s['ref']}, {s.get('date') or 'n/a'}{', updated ' + s['updated'] if s.get('updated') else ''}) — {STATUS_LABEL.get(s['status'], s['status'])}. {s['url']}")
    L.append("\n## Method and limits")
    L.append(f"Static heuristics over {findings['files_scanned']} files, then agent triage. {d['dropped']} findings marked false positive were removed. "
             "This report is engineering guidance, not legal advice. Confirm with your compliance officer and the current RBI text before relying on it.")
    return "\n".join(L) + "\n"


# ---------------- HTML ----------------
CSS = """
:root{--ink:#16140f;--muted:#6b6457;--rule:#d9d2c3;--paper:#fbf8f1;--card:#fff;--blocker:#9b1c1c;--high:#c2410c;--medium:#a16207;--low:#475569;--info:#64748b;--good:#166534;--verify:#1e40af}
*{box-sizing:border-box}html{background:var(--paper)}
body{margin:0;color:var(--ink);font:14px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif}
.wrap{max-width:1120px;margin:0 auto;padding:28px 28px 60px}
.mast{border-top:4px double var(--ink);border-bottom:1px solid var(--ink);padding:10px 0 12px;display:flex;justify-content:space-between;align-items:flex-end;gap:16px;flex-wrap:wrap}
.mast h1{font:700 34px/1.05 Georgia,"Times New Roman",serif;margin:0;letter-spacing:-.5px}
.mast .kick{font:600 11px/1 ui-monospace,Menlo,Consolas,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--muted);margin-bottom:6px}
.meta{font:12px/1.5 ui-monospace,Menlo,Consolas,monospace;color:var(--muted);text-align:right}
.chips{display:flex;gap:6px;flex-wrap:wrap;margin:10px 0 0}
.chip{border:1px solid var(--rule);background:var(--card);border-radius:999px;padding:2px 9px;font-size:12px}
.lead{display:grid;grid-template-columns:220px 1fr;gap:24px;margin:22px 0;padding-bottom:22px;border-bottom:1px solid var(--rule)}
.score{border:1px solid var(--ink);background:var(--card);padding:16px;text-align:center}
.score .n{font:700 64px/1 Georgia,serif}.score .b{font-weight:700;margin-top:4px}.score .s{font-size:11px;color:var(--muted);margin-top:6px}
.tally{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-top:12px}
.tally div{background:var(--card);border:1px solid var(--rule);padding:8px 10px}.tally b{display:block;font:700 22px/1 Georgia,serif}
.summary{font:17px/1.55 Georgia,serif}
h2{font:700 22px/1.2 Georgia,serif;margin:30px 0 10px;padding-top:10px;border-top:1px solid var(--ink)}
h3{font:600 12px/1 ui-monospace,Menlo,Consolas,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--muted);margin:22px 0 8px}
.top{counter-reset:t;display:grid;grid-template-columns:1fr 1fr;gap:12px}
.fix{background:var(--card);border:1px solid var(--rule);border-left:5px solid var(--high);padding:12px 14px;position:relative}
.fix:before{counter-increment:t;content:counter(t);position:absolute;right:12px;top:8px;font:700 28px/1 Georgia,serif;color:var(--rule)}
.fix.BLOCKER{border-left-color:var(--blocker)}.fix.MEDIUM{border-left-color:var(--medium)}.fix.LOW{border-left-color:var(--low)}
.fix h4{margin:4px 40px 6px 0;font:700 15px/1.3 Georgia,serif}.fix p{margin:4px 0}
.tag{display:inline-block;font:700 10px/1 ui-monospace,Menlo,Consolas,monospace;letter-spacing:.06em;padding:3px 6px;border-radius:3px;color:#fff;vertical-align:middle}
.BLOCKER .tag,.tag.BLOCKER{background:var(--blocker)}.tag.HIGH{background:var(--high)}.tag.MEDIUM{background:var(--medium)}.tag.LOW{background:var(--low)}.tag.INFO{background:var(--info)}.tag.GOOD{background:var(--good)}.tag.VERIFY{background:var(--verify)}
.tag.st{background:transparent;color:var(--muted);border:1px solid var(--rule)}
.where,.src{font:12px/1.5 ui-monospace,Menlo,Consolas,monospace;color:var(--muted);word-break:break-word}
.cols{display:grid;grid-template-columns:1fr 1fr;column-gap:24px}
.item{border-bottom:1px solid var(--rule);padding:10px 0}.item:last-child{border-bottom:0}
.item .t{font-weight:700}.item ul{margin:6px 0 0;padding-left:18px}.item li{margin:3px 0}
code{font:12px ui-monospace,Menlo,Consolas,monospace;background:#f1ece0;padding:1px 4px;border-radius:3px;word-break:break-word}
.goodlist .item .t:before{content:"✓ ";color:var(--good)}
.ver .item .t:before{content:"? ";color:var(--verify)}
table{width:100%;border-collapse:collapse;font-size:13px}td:first-child{white-space:nowrap}td,th{border-bottom:1px solid var(--rule);padding:6px 8px;text-align:left;vertical-align:top}th{font:600 11px ui-monospace,Menlo,Consolas,monospace;text-transform:uppercase;letter-spacing:.08em;color:var(--muted)}
.foot{margin-top:34px;padding-top:12px;border-top:4px double var(--ink);font-size:12px;color:var(--muted)}
a{color:inherit}
@media (max-width:820px){.lead,.top,.cols{grid-template-columns:1fr}.meta{text-align:left}}
@media print{html,body{background:#fff}.wrap{padding:0}.fix,.score,.tally div{break-inside:avoid}}
"""


def tag(sev):
    return f'<span class="tag {E(sev)}">{E(sev)}</span>'


def stag(status):
    return f'<span class="tag st">{E(STATUS_LABEL.get(status, status))}</span>'


def src_html(rule, sources):
    out = []
    for c in cite(rule, sources):
        label = f"{c['short']} · {c['para']}"
        out.append(f'<a href="{E(c["url"])}">{E(label)}</a>' if c["url"] else E(label))
    return " &nbsp;|&nbsp; ".join(out)


def to_html(meta, d, findings, cat):
    sources = d["sources"]
    prof = findings.get("profile") or {}
    chips = []
    if prof.get("entity_type"):
        chips.append(f"Entity: {prof['entity_type']}" + (f" ({prof['nbfc_layer']})" if prof.get("nbfc_layer") else ""))
    else:
        chips.append("Entity: not set")
    chips += [f"Signal: {k}" for k, v in findings.get("signals", {}).items() if v]
    H = [f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
         f"<title>Compliance check — {E(meta['project'])}</title><style>{CSS}</style></head><body><div class='wrap'>"]
    H.append("<header class='mast'><div><div class='kick'>India Fintech Guardrails · Compliance check</div>"
             f"<h1>{E(meta['project'])}</h1><div class='chips'>" + "".join(f"<span class='chip'>{E(c)}</span>" for c in chips) + "</div></div>"
             f"<div class='meta'>Generated {E(meta['date'])}<br>Rules verified {E(cat['verified'])} · v{E(cat['version'])}<br>{findings['files_scanned']} files scanned<br>Reviewer: {E(meta['reviewer'])}</div></header>")
    c = d["counts"]
    H.append("<section class='lead'><div><div class='score'><div class='n'>" + str(d["score"]) + "</div>"
             f"<div class='b'>{E(d['band'])}</div><div class='s'>Guardrail score (heuristic, not a compliance rating)</div></div>"
             "<div class='tally'>" + "".join(f"<div>{s.title()}<b>{c[s]}</b></div>" for s in ["BLOCKER", "HIGH", "MEDIUM", "LOW"]) + "</div></div>"
             "<div class='summary'>" + E(meta.get("summary") or
                                         f"{len(d['bad'])} rule areas need fixes, {len(d['good'])} look good, and {len(d['verify'])} need a human to confirm. Start with the top fixes below.") +
             f"<p class='where' style='margin-top:12px'>Bad = confirmed or auto-detected (medium/high confidence). Verify = low-confidence hits and process checks. {d['dropped']} false positives removed.</p></div></section>")

    H.append("<h2>Top fixes required</h2><div class='top'>")
    for g in d["top"]:
        r = g["rule"]
        fix = next((i["fix_override"] for i in g["items"] if i.get("fix_override")), r["fix"])
        where = ", ".join(loc(i) for i in g["items"][:3]) + (" …" if len(g["items"]) > 3 else "")
        H.append(f"<div class='fix {g['severity']}'>{tag(g['severity'])} {stag(r['status'])} <span class='where'>{E(r['id'])}</span>"
                 f"<h4>{E(r['title'])}</h4><p>{E(fix)}</p><p class='where'>Where: {E(where)}</p><p class='src'>{src_html(r, sources)}</p></div>")
    if not d["top"]:
        H.append("<p>No issues found by these checks.</p>")
    H.append("</div>")

    H.append("<h2>What's good</h2><div class='cols goodlist'>")
    for g in d["good"]:
        i = g["items"][0]
        H.append(f"<div class='item'><div class='t'>{E(g['rule']['id'])} · {E(g['rule']['title'])}</div><div>{E(i['message'])}</div><div class='where'>{E(loc(i))}</div></div>")
    if not d["good"]:
        H.append("<p>Nothing positive detected automatically. Add evidence in the review file.</p>")
    H.append("</div>")
    H.append("<h2>What's bad</h2>")
    for area, label in AREA.items():
        gs = [g for g in d["bad"] if g["rule"]["area"] == area]
        if not gs:
            continue
        H.append(f"<h3>{E(label)}</h3>")
        for g in gs:
            r = g["rule"]
            lis = []
            for i in g["items"][:6]:
                snip = f" <code>{E(i['snippet'])}</code>" if i.get("snippet") else ""
                note = f" <em>— {E(i['note'])}</em>" if i.get("note") else ""
                auto = "" if i.get("verdict") in ("confirmed",) else " <span class='where'>(auto)</span>"
                lis.append(f"<li><span class='where'>{E(loc(i))}</span> {E(i['message'])}{snip}{note}{auto}</li>")
            more = f"<li class='where'>+{len(g['items']) - 6} more</li>" if len(g["items"]) > 6 else ""
            H.append(f"<div class='item'><div class='t'>{tag(g['severity'])} {stag(r['status'])} {E(r['id'])} · {E(r['title'])}</div>"
                     f"<div>{E(r['requirement'])}</div><ul>{''.join(lis)}{more}</ul><div class='src'>{src_html(r, sources)}</div></div>")
    if not d["bad"]:
        H.append("<p>No issues found by these checks.</p>")

    H.append("<h2>Verify with a human</h2><p class='where'>Low-confidence hits, items needing more info, and rules that code cannot prove. Ask the owner for evidence.</p>"
             "<table><tr><th>Rule</th><th>What to confirm</th><th>Status</th><th>Source</th></tr>")
    for g in d["verify"]:
        r = g["rule"]
        i = g["items"][0]
        what = i.get("note") or (r["requirement"] if i.get("verdict") == "process" else i["message"])
        where = "" if not i.get("file") else f"<div class='where'>{E(loc(i))}</div>"
        H.append(f"<tr><td class='src'>{E(r['id'])}</td><td><b>{E(r['title'])}</b><div>{E(what)}</div>{where}</td>"
                 f"<td>{stag(r['status'])}</td><td class='src'>{src_html(r, sources)}</td></tr>")
    H.append("</table>")

    if d["deadlines"]:
        H.append("<h2>Dates ahead</h2><table><tr><th>Date</th><th>Instrument</th><th>Note</th></tr>")
        for x in d["deadlines"]:
            H.append(f"<tr><td>{E(x['date'])}</td><td>{E(x['what'])}</td><td>{E(x['note'])}</td></tr>")
        H.append("</table>")

    H.append("<h2>Sources</h2><table><tr><th>Instrument</th><th>Reference</th><th>Date</th><th>Status</th></tr>")
    for s in d["used_sources"]:
        name = f"<a href='{E(s['url'])}'>{E(s['name'])}</a>" if s.get("url") else E(s["name"])
        dates = E((s.get("date") or "n/a") + (f" (updated {s['updated']})" if s.get("updated") else ""))
        H.append(f"<tr><td>{name}</td><td class='src'>{E(s['ref'])}</td><td class='src'>{dates}</td><td>{E(STATUS_LABEL.get(s['status'], s['status']))}</td></tr>")
    H.append("</table>")
    H.append("<div class='foot'><b>Method and limits.</b> Static heuristics over the codebase, then agent triage against the rule catalog. "
             "Findings marked (auto) were not individually confirmed. This is engineering guidance, not legal advice. "
             "Confirm with your compliance officer and the current text on rbi.org.in before relying on it. "
             "Built with india-fintech-guardrails (MIT).</div></div></body></html>")
    return "".join(H)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("findings")
    ap.add_argument("--review")
    ap.add_argument("--rules", default=str(HERE / "rules.json"))
    ap.add_argument("--out", default="compliance-report")
    ap.add_argument("--project")
    a = ap.parse_args(argv)
    findings = load(a.findings)
    review = load(a.review) if a.review and Path(a.review).exists() else {}
    cat = load(a.rules)
    d = build(findings, review, cat)
    meta = {"project": a.project or review.get("project") or findings.get("root", "Project"),
            "reviewer": review.get("reviewer", "india-fintech-guardrails (unreviewed scan)"),
            "summary": review.get("summary"), "date": dt.date.today().isoformat()}
    Path(a.out + ".html").write_text(to_html(meta, d, findings, cat), encoding="utf-8")
    Path(a.out + ".md").write_text(to_md(meta, d, findings, cat), encoding="utf-8")
    print(f"Score {d['score']}/100 ({d['band']}). Bad rules: {len(d['bad'])}, good: {len(d['good'])}, verify: {len(d['verify'])}.")
    print(f"Wrote {a.out}.html and {a.out}.md")


if __name__ == "__main__":
    main()
