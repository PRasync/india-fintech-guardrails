#!/usr/bin/env python3
"""Lint the skill before every commit and in CI. Exit 1 on any error.

Checks
  layout      only SKILL.md, LICENSE.txt, scripts/, references/, assets/ ship in the skill folder
  frontmatter name matches folder, length limits from agentskills.io, version in sync
  body        SKILL.md under 500 lines; every reference file linked; references one level deep;
              files over 100 lines carry a table of contents
  catalog     unique ids, enums, sources, detector links, regexes compile, every rule documented
  safety      scripts import only allow-listed stdlib modules; no network, shell, eval or exec

Run from anywhere: python3 tools/check_skill.py
(tools/build.py --check separately confirms generated files are current.)
"""
import ast
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
NAME = "india-fintech-guardrails"
SKILL = REPO / "skills" / NAME

SEV = {"BLOCKER", "HIGH", "MEDIUM", "LOW", "INFO"}
STATUS = {"binding", "guidance", "voluntary", "upcoming", "watch"}
CHECK = {"code", "config", "design", "process"}
ENTITY = {"nbfc", "bank", "lsp", "vendor"}
PRODUCTS = {"digital_lending", "payments", "upi_psp", "aadhaar", "ai"}
KINDS = {"regex", "multiline", "guarded", "same_file", "repo_signal", "region", "retention", "secret", "good"}
ID_RE = re.compile(r"\b(DL|DP|CY|AU|AI|NP)-\d{2}\b")

ALLOWED_TOP = {"SKILL.md", "LICENSE.txt", "AGENTS.md", "metadata.json", "scripts", "references", "assets"}
ALLOWED_IMPORTS = {"__future__", "argparse", "datetime", "hashlib", "html", "json", "os", "re", "sys", "pathlib"}
BANNED_NAMES = {"eval", "exec", "compile", "__import__", "breakpoint"}
BANNED_ATTRS = {"system", "popen", "spawnl", "spawnv", "execv", "execl", "urlopen", "socket", "connect",
                "remove", "unlink", "rmtree", "rmdir", "chmod", "removedirs"}


def frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return None, text
    fm, cur = {}, None
    for line in m.group(1).splitlines():
        k, sep, v = line.strip().partition(":")
        v = v.strip()
        if sep and v and v[0] not in "'\"|>" and (": " in v or " #" in v or v[0] in "&*!%@`{[,"):
            fm.setdefault("_yaml_errors", []).append(f"{k.strip()}: unquoted value has ': ' or other YAML syntax")
        if re.match(r"^\S[^:]*:", line):
            k, _, v = line.partition(":")
            cur = k.strip()
            fm[cur] = v.strip().strip('"')
        elif cur and line.startswith("  "):
            k, _, v = line.strip().partition(":")
            fm[f"{cur}.{k.strip()}"] = v.strip().strip('"')
    return fm, text[m.end():]


def check_layout(errs):
    for p in SKILL.iterdir():
        if p.name not in ALLOWED_TOP:
            errs.append(f"layout: {p.name} should not ship in the skill folder (move it to the repo root)")
    for p in SKILL.rglob("*"):
        if p.name == "__pycache__" or p.suffix in {".pyc", ".zip", ".skill"}:
            errs.append(f"layout: build artifact {p.relative_to(REPO)}")


def check_frontmatter(errs, cat_version):
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    fm, body = frontmatter(text)
    if fm is None:
        errs.append("SKILL.md: missing YAML frontmatter")
        return "", {}
    for e in fm.get("_yaml_errors", []):
        errs.append(f"SKILL.md frontmatter is not strict YAML ({e}); quote it or reword. Strict parsers (npx skills, Gemini CLI) reject it")
    if fm.get("name") != NAME or SKILL.name != NAME:
        errs.append("SKILL.md: name must match the folder name")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", fm.get("name", "")) or len(fm.get("name", "")) > 64:
        errs.append("SKILL.md: name must be lowercase letters, digits and single hyphens, max 64")
    if not 1 <= len(fm.get("description", "")) <= 512:
        errs.append("SKILL.md: keep description within 512 characters (spec allows 1024; strict scanners flag >512)")
    if len(fm.get("compatibility", "")) > 500:
        errs.append("SKILL.md: compatibility must be at most 500 characters")
    if fm.get("license") != "MIT":
        errs.append("SKILL.md: license should be MIT")
    ver = fm.get("metadata.version", "")
    if ver != cat_version:
        errs.append(f"version mismatch: SKILL.md {ver} vs rules.json {cat_version}")
    for extra in ("plugin.json",):
        pj = REPO / ".claude-plugin" / extra
        if pj.exists() and json.loads(pj.read_text(encoding="utf-8")).get("version") != cat_version:
            errs.append(f"version mismatch: {extra} vs rules.json {cat_version} (run tools/build.py)")
    md = json.loads((SKILL / "metadata.json").read_text(encoding="utf-8"))
    if md.get("version") != cat_version:
        errs.append(f"version mismatch: metadata.json vs rules.json {cat_version} (run tools/build.py)")
    mp = json.loads((REPO / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    for plug in mp.get("plugins", []):
        if plug.get("version") and plug["version"] != cat_version:
            errs.append(f"version mismatch: marketplace.json {plug['version']} vs rules.json {cat_version}")
    if f"## {cat_version}" not in (REPO / "CHANGELOG.md").read_text(encoding="utf-8"):
        errs.append(f"CHANGELOG.md has no entry for {cat_version}")
    if len(text.splitlines()) > 500:
        errs.append("SKILL.md: keep the body under 500 lines")
    return body, fm


def check_references(errs, body):
    refs = {}
    for p in sorted((SKILL / "references").glob("*.md")):
        t = p.read_text(encoding="utf-8")
        refs[p.name] = t
        if f"references/{p.name}" not in body:
            errs.append(f"references/{p.name} not linked from SKILL.md")
        for other in (SKILL / "references").glob("*.md"):
            if other.name != p.name and re.search(rf"`?{re.escape(other.name)}`?", t):
                errs.append(f"references/{p.name} links to {other.name}; keep references one level deep")
        if len(t.splitlines()) > 100 and "## Contents" not in t:
            errs.append(f"references/{p.name} is over 100 lines; add a '## Contents' list")
    for link in re.findall(r"`((?:references|assets|scripts)/[^`\s]+)`", body):
        if not (SKILL / link).exists():
            errs.append(f"SKILL.md mentions missing file {link}")
    return refs


def check_catalog(errs, cat, refs):
    ids = [r["id"] for r in cat["rules"]]
    if len(ids) != len(set(ids)):
        errs.append("duplicate rule ids")
    for r in cat["rules"]:
        rid = r["id"]
        for k in ("id", "area", "title", "requirement", "fix", "severity", "status", "applies_to", "sources", "check"):
            if k not in r:
                errs.append(f"{rid}: missing {k}")
        if r.get("severity") not in SEV:
            errs.append(f"{rid}: bad severity {r.get('severity')}")
        if r.get("status") not in STATUS:
            errs.append(f"{rid}: bad status {r.get('status')}")
        if r.get("check") not in CHECK:
            errs.append(f"{rid}: bad check {r.get('check')}")
        if not set(r.get("applies_to", [])) <= ENTITY:
            errs.append(f"{rid}: bad applies_to")
        if not set(r.get("requires", [])) <= PRODUCTS:
            errs.append(f"{rid}: bad requires")
        for s in r.get("sources", []):
            if s["src"] not in cat["sources"]:
                errs.append(f"{rid}: unknown source {s['src']}")
        if r.get("status") == "upcoming" and not r.get("effective"):
            errs.append(f"{rid}: upcoming rule needs an effective date")
    for d in cat["detectors"]:
        if d["rule"] not in ids:
            errs.append(f"{d['id']}: unknown rule {d['rule']}")
        if d["kind"] not in KINDS:
            errs.append(f"{d['id']}: unknown kind {d['kind']}")
        for k in ("pattern", "guard", "also", "path", "unless"):
            if k in d:
                try:
                    re.compile(d[k])
                except re.error as e:
                    errs.append(f"{d['id']}: {k} regex error {e}")
        for w in d.get("when", []) + d.get("when_any", []):
            if w not in cat["signals"]:
                errs.append(f"{d['id']}: unknown signal {w}")
    files = {p.stem for p in (REPO / "rules").glob("*.md") if not p.name.startswith("_")}
    for rid in sorted(set(ids) - files):
        errs.append(f"{rid}: no rules/{rid}.md")
    for rid in sorted(files - set(ids)):
        errs.append(f"rules/{rid}.md is not in rules.json (run tools/build.py)")
    ref_ids = set()
    for text in refs.values():
        ref_ids |= {m.group(0) for m in ID_RE.finditer(text)}
    for rid in ids:
        if rid not in ref_ids:
            errs.append(f"{rid}: not documented in references/")
    for rid in sorted(ref_ids - set(ids)):
        errs.append(f"references mention unknown rule {rid}")
    for k in cat["sources"]:
        if f"`{k}`" not in refs.get("sources.md", ""):
            errs.append(f"source {k} missing from references/sources.md")
    return ids


def check_safety(errs):
    for p in sorted((SKILL / "scripts").glob("*.py")):
        tree = ast.parse(p.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                mods = [a.name.split(".")[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                mods = [(node.module or "").split(".")[0]]
            else:
                mods = []
            for m in mods:
                if m not in ALLOWED_IMPORTS:
                    errs.append(f"safety: {p.name} imports {m}")
            if isinstance(node, ast.Call):
                f = node.func
                if (isinstance(f, ast.Name) and f.id in BANNED_NAMES) or \
                        (isinstance(f, ast.Attribute) and f.attr in BANNED_ATTRS):
                    name = f.id if isinstance(f, ast.Name) else f.attr
                    errs.append(f"safety: {p.name}:{node.lineno} calls {name}()")


def main():
    errs = []
    cat = json.loads((SKILL / "scripts" / "rules.json").read_text(encoding="utf-8"))
    check_layout(errs)
    body, _ = check_frontmatter(errs, cat.get("version", ""))
    refs = check_references(errs, body)
    ids = check_catalog(errs, cat, refs)
    check_safety(errs)
    if errs:
        print("\n".join("ERROR " + e for e in errs))
        sys.exit(1)
    print(f"OK: {len(ids)} rules, {len(cat['detectors'])} detectors, {len(cat['sources'])} sources, "
          f"{len(refs)} reference files, version {cat['version']}, layout and safety checks passed.")


if __name__ == "__main__":
    main()
