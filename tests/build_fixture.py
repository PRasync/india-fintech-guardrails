#!/usr/bin/env python3
"""Copy a fixture app into a working folder.

The bad app needs a hard-coded API key so the scanner has something to catch.
No such key is stored in the repo: this script assembles an obviously fake one
at run time from pieces, so secret scanners (gitleaks, Snyk, GitHub push protection) stay quiet.

Usage: python3 tests/build_fixture.py bad-lending-app <target-dir>
       python3 tests/build_fixture.py good-lending-app <target-dir>
"""
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIXTURES = HERE / "fixtures"

# Pieces of a fake key. Joined only at run time; never valid anywhere.
_PIECES = ("s", "k-", "QuickLoan", "Prod", "Key", "0f1e2d3c", "4b5a6978")
FAKE_TAIL = "ProdKey0f1e"  # tests assert this text never appears unmasked


def fake_key() -> str:
    return "".join(_PIECES)


def fake(*parts: str) -> str:
    """Join pieces at run time so no credential-shaped string sits in the repo."""
    return "".join(parts)


def build(app: str, target: Path) -> Path:
    src = FIXTURES / app
    if not src.is_dir():
        raise SystemExit(f"unknown fixture {app}; pick one of {sorted(p.name for p in FIXTURES.iterdir())}")
    target.mkdir(parents=True, exist_ok=True)
    shutil.copytree(src, target, dirs_exist_ok=True)
    if app == "bad-lending-app":
        (target / "backend" / "config.py").write_text(
            f'OPENAI_API_KEY = "{fake_key()}"\nDB_HOST = "loans-db.internal"\n', encoding="utf-8"
        )
    return target


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    out = build(sys.argv[1], Path(sys.argv[2]))
    print(f"built {sys.argv[1]} in {out}")
