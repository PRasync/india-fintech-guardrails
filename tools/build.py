#!/usr/bin/env python3
"""Build the skill from its sources.

Single source of truth (edit these):
  rules/<ID>.md            one file per rule: YAML frontmatter + sections
  catalog/meta.json        version, labels, area order
  catalog/sources.json     every cited instrument, with the date it was last verified
  catalog/signals.json     repo signals the scanner computes (lending, llm, upi...)
  catalog/detectors.json   scanner detectors, each tied to a rule id

Generated (never edit by hand; CI fails if stale):
  skills/.../scripts/rules.json       machine catalog for scan.py and render_report.py
  skills/.../references/<area>.md     contents list, rules table and rule details (GENERATED blocks)
  skills/.../references/sources.md    the source register
  skills/.../AGENTS.md                the full compiled rulebook, for agents without skill support
  skills/.../metadata.json            version, counts, abstract
  version fields in SKILL.md and .claude-plugin/*.json

Usage:
  python3 tools/build.py           write everything
  python3 tools/build.py --check   write nothing; exit 1 if any generated file is stale

Needs Python 3.10+ and PyYAML (pip install pyyaml), at build time only.
The skill's own scripts stay standard-library.
"""
import json
import re
import sys
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
SKILL = REPO / "skills" / "india-fintech-guardrails"
CAT = REPO / "catalog"
RULES_DIR = REPO / "rules"

SEVERITIES = ["BLOCKER", "HIGH", "MEDIUM", "LOW", "INFO"]
STATUSES = {"binding", "guidance", "voluntary", "upcoming", "watch"}
CHECKS = {"code", "config", "design", "process"}
ENTITIES = {"nbfc", "bank", "lsp", "vendor"}
PRODUCTS = {"digital_lending", "payments", "upi_psp", "aadhaar", "ai"}
SECTIONS = ["Requirement", "Why", "Fix", "Incorrect", "Correct", "Notes"]
REQUIRED_SECTIONS = ["Requirement", "Fix"]
BEGIN = "<!-- BEGIN GENERATED: rules table. Edit rules/<ID>.md and run tools/build.py, not this table. -->"
END = "<!-- END GENERATED -->"
BEGIN_D = "<!-- BEGIN GENERATED: rule details. Edit rules/<ID>.md and run tools/build.py. -->"
END_D = "<!-- END GENERATED DETAILS -->"
BEGIN_C = "<!-- BEGIN GENERATED: contents -->"
END_C = "<!-- END GENERATED CONTENTS -->"
STATUS_LABEL = {"binding": "Binding", "guidance": "Guidance", "voluntary": "Voluntary",
                "upcoming": "Upcoming", "watch": "Watch"}


class BuildError(Exception):
    pass


def load_json(name):
    return json.loads((CAT / name).read_text(encoding="utf-8"))


def parse_rule(path, meta, sources):
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not m:
        raise BuildError(f"{path.name}: missing frontmatter")
    fm = yaml.safe_load(m.group(1)) or {}
    body = m.group(2)
    rid = fm.get("id")
    errs = []
    if rid != path.stem:
        errs.append(f"id {rid!r} does not match file name")
    prefix = (rid or "").split("-")[0]
    area_for_prefix = dict(zip(meta["prefix_order"], ["lending", "data", "cyber", "audit", "ai", "npci"]))
    if area_for_prefix.get(prefix) != fm.get("area"):
        errs.append(f"area {fm.get('area')!r} does not match prefix {prefix}")
    if fm.get("severity") not in SEVERITIES:
        errs.append(f"severity {fm.get('severity')!r}")
    if fm.get("status") not in STATUSES:
        errs.append(f"status {fm.get('status')!r}")
    if fm.get("check") not in CHECKS:
        errs.append(f"check {fm.get('check')!r}")
    if not set(fm.get("applies_to") or []) <= ENTITIES or not fm.get("applies_to"):
        errs.append(f"applies_to {fm.get('applies_to')!r}")
    if not set(fm.get("requires") or []) <= PRODUCTS:
        errs.append(f"requires {fm.get('requires')!r}")
    if fm.get("status") == "upcoming" and not fm.get("effective"):
        errs.append("upcoming rule needs an effective date")
    srcs = fm.get("sources") or []
    if not srcs:
        errs.append("no sources")
    for s in srcs:
        if s.get("src") not in sources:
            errs.append(f"unknown source {s.get('src')!r} (add it to catalog/sources.json)")
        if not s.get("para"):
            errs.append(f"source {s.get('src')} has no para; write the paragraph, or 'verify para' if unsure")
    parts = re.split(r"^## (.+?)\s*$", body, flags=re.M)
    if parts[0].strip():
        errs.append("text before the first '## ' section")
    sec = {}
    for name, content in zip(parts[1::2], parts[2::2]):
        if name not in SECTIONS:
            errs.append(f"unknown section '## {name}' (allowed: {', '.join(SECTIONS)})")
        sec[name] = content.strip()
    for name in REQUIRED_SECTIONS:
        if not sec.get(name):
            errs.append(f"missing '## {name}'")
    if ("Incorrect" in sec) != ("Correct" in sec):
        errs.append("give both '## Incorrect' and '## Correct', or neither")
    if fm.get("severity") == "BLOCKER" and fm.get("check") == "code" and "Incorrect" not in sec:
        errs.append("BLOCKER code rules need '## Incorrect' and '## Correct' examples")
    if errs:
        raise BuildError(f"rules/{path.name}: " + "; ".join(errs))
    return {
        "id": rid, "area": fm["area"], "title": fm["title"], "requirement": sec["Requirement"],
        "fix": sec["Fix"], "severity": fm["severity"], "status": fm["status"],
        "sources": [{"src": s["src"], "para": str(s["para"]), "para_label": para_label(str(s["para"]))}
                    for s in srcs],
        "applies_to": fm["applies_to"], "requires": fm.get("requires") or [], "check": fm["check"],
        "effective": fm.get("effective"), "why": sec.get("Why", ""),
    }, sec


NAMED_PARA = re.compile(r"^(Act|Rules?|Section|ss?\.|Ch\.|Chapter|directions?|Circular|OC|Annex)", re.I)


def para_label(para):
    """'13(1)' -> 'para 13(1)'; '93-97' -> 'paras 93-97'; 'Rule 6' stays; free text goes in brackets."""
    if para[:1].isdigit():
        many = re.search(r"[\d)]\s*[-\u2013,;]\s*\(?\d|\band\b", para)
        return f"{'paras' if many else 'para'} {para}"
    return para if NAMED_PARA.match(para) else f"({para})"


def cite(s, sources):
    return f"{sources[s['src']]['short']} {para_label(s['para'])}"


def status_label(r):
    lab = STATUS_LABEL[r["status"]]
    return f"{lab} from {r['effective']}" if r["status"] == "upcoming" and r.get("effective") else lab


def rules_table(rules, sources):
    out = [BEGIN, "| ID | Rule | Source | Status | Severity |", "|---|---|---|---|---|"]
    for r in rules:
        src = "; ".join(cite(s, sources) for s in r["sources"])
        out.append(f"| {r['id']} | {r['title']} | {src} | {status_label(r)} | {r['severity']} |")
    out.append(END)
    return "\n".join(out)


def put_table(text, table, fname):
    if BEGIN in text and END in text:
        return re.sub(re.escape(BEGIN) + r".*?" + re.escape(END), lambda _: table, text, count=1, flags=re.S)
    # first run: swap the hand-written table under "## Rules" for the generated block
    lines = text.split("\n")
    try:
        h = next(i for i, l in enumerate(lines) if l.strip() == "## Rules")
        start = next(i for i in range(h + 1, len(lines)) if lines[i].startswith("|"))
    except StopIteration:
        raise BuildError(f"references/{fname}: no '## Rules' table and no GENERATED markers")
    end = start
    while end < len(lines) and lines[end].startswith("|"):
        end += 1
    return "\n".join(lines[:start] + [table] + lines[end:])


def rule_detail(r, s, sources, level="###", links=False):
    cites = "; ".join(
        f"[{cite(x, sources)}]({sources[x['src']]['url']})" if links and sources[x["src"]].get("url") else cite(x, sources)
        for x in r["sources"])
    out = ["", f"{level} {r['id']} · {r['title']}", "",
           f"**{r['severity']}** · {status_label(r)} · applies to {', '.join(r['applies_to'])}"
           + (f" · when the product has {', '.join(r['requires'])}" if r["requires"] else "")
           + f" · checked by {r['check']}", "", f"Sources: {cites}", "", r["requirement"]]
    if s.get("Why"):
        out += ["", f"**Why.** {s['Why']}"]
    out += ["", f"**Fix.** {r['fix']}"]
    for k in ("Incorrect", "Correct", "Notes"):
        if s.get(k):
            out += ["", f"**{k}.**", "", s[k]]
    return out


def put_block(text, begin, end, block, append_heading=None):
    if begin in text and end in text:
        return re.sub(re.escape(begin) + r".*?" + re.escape(end), lambda _: block, text, count=1, flags=re.S)
    return text.rstrip("\n") + "\n\n" + block + "\n"


def contents_block(text):
    heads = [h for h in re.findall(r"(?m)^## (.+)$", text) if h.strip() != "Contents"]
    return "\n".join([BEGIN_C, "## Contents", ""] + [f"- {h}" for h in heads] + [END_C])


def put_contents(text):
    block = contents_block(text)
    if BEGIN_C in text:
        return re.sub(re.escape(BEGIN_C) + r".*?" + re.escape(END_C), lambda _: block, text, count=1, flags=re.S)
    first, _, rest = text.partition("\n")
    return f"{first}\n\n{block}\n{rest}"


def sources_md(sources, meta):
    out = ["# Source register", "",
           "Generated from `catalog/sources.json` by `tools/build.py`. Each row shows the date it was last checked "
           "against the official page. RBI updates consolidated directions in place, so re-check the \"updated as on\" "
           "date on rbi.org.in before a high-stakes review.", "",
           "| Key | Instrument | Reference | Issued | Updated / effective | Status | Verified | Link |",
           "|---|---|---|---|---|---|---|---|"]
    for k, s in sources.items():
        when = []
        if s.get("updated"):
            when.append(f"updated {s['updated']}")
        if s.get("effective"):
            when.append(f"effective {s['effective']}")
        cell = "; ".join(when)
        if s.get("effective_note"):
            cell = f"{cell} ({s['effective_note']})" if cell else s["effective_note"]
        out.append(f"| `{k}` | {s['name']} | {s.get('ref') or ''} | {s.get('date') or ''} | {cell} | "
                   f"{s.get('status', '')} | {s.get('verified', '')} | {s.get('url') or ''} |")
    return "\n".join(out) + "\n"


def agents_md(rules, secs, sources, meta, counts):
    v = f"{meta['version']}" + (f" ({meta['release_label']})" if meta.get("release_label") else "")
    out = [f"# India Fintech Guardrails — compiled rulebook", "",
           f"**Version {v}** · {counts['rules']} rules · sources verified {meta['verified']}–"
           f"{max(s.get('verified', '') for s in sources.values())}", "",
           "> Generated by `tools/build.py` from `rules/*.md`. If your agent supports skills, use `SKILL.md` "
           "instead: it loads only what a task needs. This file is for tools that read a single instructions file "
           "(AGENTS.md, Copilot instructions, Cursor rules, Amazon Q project rules). Engineering guidance, not legal advice.",
           "", "## Abstract", "", meta["abstract"], "",
           "## How to apply these rules", "",
           "- Before writing or changing code that touches lending, KYC, Aadhaar, payments, UPI, borrower data, "
           "logging, cloud regions or AI features, check the rules for that area.",
           "- If a change would break a rule, say so before writing it, in this form: "
           "`⚠ DL-02 · BLOCKER · Binding — <what and why>. Source: <instrument> para <n>.` Then propose the compliant version.",
           "- Respect the status label. **Binding** is law in force. **Guidance** is what RBI examiners expect. "
           "**Voluntary** is best practice. **Upcoming** has a start date. **Watch** is reported, not issued. "
           "Never present guidance as law.",
           "- Cite only the paragraphs given here. Never invent a paragraph number, threshold or date.",
           "- Never say a system is compliant. Say what these checks found and what a human must still verify.",
           "", "## Contents", ""]
    by_area = {}
    for r in rules:
        by_area.setdefault(r["area"], []).append(r)
    areas = [a for a in meta["area_files"] if a in by_area]
    for i, a in enumerate(areas, 1):
        ids = by_area[a]
        out.append(f"{i}. [{meta['area_titles'][a]}](#{i}-{meta['area_titles'][a].lower().replace(' ', '-')}) "
                   f"— {ids[0]['id']} to {ids[-1]['id']}")
    for i, a in enumerate(areas, 1):
        out += ["", f"## {i}. {meta['area_titles'][a]}"]
        for r in by_area[a]:
            out += rule_detail(r, secs[r["id"]], sources, links=True)
    return "\n".join(out) + "\n"


def build():
    meta, sources = load_json("meta.json"), load_json("sources.json")
    signals, detectors = load_json("signals.json"), load_json("detectors.json")
    order = {p: i for i, p in enumerate(meta["prefix_order"])}
    files = sorted(RULES_DIR.glob("*.md"), key=lambda p: (order.get(p.stem.split("-")[0], 99), p.stem))
    files = [f for f in files if not f.name.startswith("_")]
    rules, secs, errors = [], {}, []
    for f in files:
        try:
            r, s = parse_rule(f, meta, sources)
            rules.append(r)
            secs[r["id"]] = s
        except BuildError as e:
            errors.append(str(e))
    ids = [r["id"] for r in rules]
    for d in detectors:
        if d["rule"] not in ids:
            errors.append(f"catalog/detectors.json: {d['id']} points at unknown rule {d['rule']}")
        for k in ("pattern", "also", "guard", "path", "unless"):
            if k in d:
                try:
                    re.compile(d[k])
                except re.error as e:
                    errors.append(f"catalog/detectors.json: {d['id']}.{k}: {e}")
    for k, s in signals.items():
        try:
            re.compile(s["pattern"])
        except re.error as e:
            errors.append(f"catalog/signals.json: {k}: {e}")
    for k, s in sources.items():
        for f in ("name", "short", "status", "verified"):
            if not s.get(f):
                errors.append(f"catalog/sources.json: {k} has no {f}")
    if errors:
        raise BuildError("\n".join(errors))

    counts = {"rules": len(rules), "detectors": len(detectors), "sources": len(sources),
              "by_severity": {sv: sum(r["severity"] == sv for r in rules) for sv in SEVERITIES},
              "by_area": {a: sum(r["area"] == a for r in rules) for a in meta["area_files"]},
              "with_examples": sum("Incorrect" in secs[i] for i in ids)}
    out = {}
    catalog = {"catalog": meta["catalog"], "version": meta["version"], "verified": meta["verified"],
               "severity_order": meta["severity_order"], "status_meaning": meta["status_meaning"],
               "sources": sources, "signals": signals, "rules": rules, "detectors": detectors}
    out[SKILL / "scripts" / "rules.json"] = json.dumps(catalog, indent=2, ensure_ascii=False) + "\n"
    for area, fname in meta["area_files"].items():
        p = SKILL / "references" / fname
        area_rules = [r for r in rules if r["area"] == area]
        text = put_table(p.read_text(encoding="utf-8"), rules_table(area_rules, sources), fname)
        detail = [BEGIN_D, "## Rule details", "",
                  "Every rule in full. Open this section only for the rule you are applying."]
        for r in area_rules:
            detail += rule_detail(r, secs[r["id"]], sources)
        text = put_block(text, BEGIN_D, END_D, "\n".join(detail + ["", END_D]))
        out[p] = put_contents(text)
    out[SKILL / "references" / "sources.md"] = sources_md(sources, meta)
    out[SKILL / "AGENTS.md"] = agents_md(rules, secs, sources, meta, counts)
    out[SKILL / "metadata.json"] = json.dumps({
        "name": meta["catalog"], "version": meta["version"], "release_label": meta.get("release_label"),
        "organization": meta["organization"], "repository": f"https://github.com/{meta['github']}",
        "rules_verified": meta["verified"], "abstract": meta["abstract"], "counts": counts,
        "references": sorted({s["url"] for s in sources.values() if s.get("url")}),
    }, indent=2, ensure_ascii=False) + "\n"
    skill_md = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    out[SKILL / "SKILL.md"] = re.sub(r"(?m)^(  version: ).*$", lambda m: m.group(1) + meta["version"], skill_md, count=1)
    for name in ("marketplace.json", "plugin.json"):
        p = REPO / ".claude-plugin" / name
        if p.exists():
            d = json.loads(p.read_text(encoding="utf-8"))
            if name == "marketplace.json":
                for pl in d.get("plugins", []):
                    pl["version"] = meta["version"]
            else:
                d["version"] = meta["version"]
            out[p] = json.dumps(d, indent=2, ensure_ascii=False) + "\n"
    return out, counts


def main(argv):
    check = "--check" in argv
    try:
        out, counts = build()
    except BuildError as e:
        print(f"BUILD FAILED\n{e}")
        return 1
    stale = [p for p, text in out.items() if not p.exists() or p.read_text(encoding="utf-8") != text]
    if check:
        if stale:
            print("Stale generated files (run python3 tools/build.py and commit):")
            print("\n".join(f"  {p.relative_to(REPO)}" for p in stale))
            return 1
        print(f"OK: generated files are up to date ({counts['rules']} rules).")
        return 0
    for p in stale:
        p.write_text(out[p], encoding="utf-8")
    print(f"Built {counts['rules']} rules, {counts['detectors']} detectors, {counts['sources']} sources; "
          f"{counts['with_examples']} rules with examples; wrote {len(stale)} file(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
