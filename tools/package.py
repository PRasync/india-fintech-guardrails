#!/usr/bin/env python3
"""Package a release into dist/:
  india-fintech-guardrails.skill   the skill folder as a zip (upload to Claude.ai, ChatGPT, Gemini CLI)
  AGENTS.md                        the compiled rulebook, for tools without skill support
  NOTES.md                         this version's CHANGELOG section, for the GitHub release

The zip is reproducible: sorted entries, fixed timestamps, no caches.
"""
import json
import re
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SKILL = REPO / "skills" / "india-fintech-guardrails"


def notes(version):
    text = (REPO / "CHANGELOG.md").read_text(encoding="utf-8")
    m = re.search(rf"^## {re.escape(version)}\b.*?$(.*?)(?=^## |\Z)", text, re.M | re.S)
    if not m:
        raise SystemExit(f"CHANGELOG.md has no section for {version}")
    return m.group(1).strip() + "\n"


def main():
    out = REPO / "dist"
    out.mkdir(exist_ok=True)
    version = json.loads((REPO / "catalog" / "meta.json").read_text(encoding="utf-8"))["version"]
    target = out / "india-fintech-guardrails.skill"
    files = sorted(p for p in SKILL.rglob("*") if p.is_file()
                   and "__pycache__" not in p.parts and p.suffix != ".pyc" and p.name != ".DS_Store")
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for p in files:
            info = zipfile.ZipInfo(f"{SKILL.name}/{p.relative_to(SKILL).as_posix()}", date_time=(1980, 1, 1, 0, 0, 0))
            info.external_attr = 0o644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, p.read_bytes())
    (out / "AGENTS.md").write_bytes((SKILL / "AGENTS.md").read_bytes())
    (out / "NOTES.md").write_text(notes(version), encoding="utf-8")
    print(f"dist/{target.name}: {len(files)} files, {target.stat().st_size // 1024} KB (v{version})")


if __name__ == "__main__":
    sys.exit(main())
