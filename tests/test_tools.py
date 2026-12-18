"""Tests for the maintainer tools: build, regulatory watch, packaging.

Run from the repo root: python3 -m unittest discover -s tests -v
"""
import datetime as dt
import importlib.util
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parent.parent


def load(name):
    spec = importlib.util.spec_from_file_location(name, REPO / "tools" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


try:
    import yaml  # noqa: F401
    HAVE_YAML = True
except ImportError:
    HAVE_YAML = False

regwatch = load("regwatch")
CFG = json.loads((REPO / "catalog" / "watch.json").read_text())

RSS = """﻿<?xml version="1.0" encoding="utf-8"?>
<rss version="2.0"><channel><title>NOTIFICATIONS FROM RBI</title>
<item><title>Reserve Bank of India (Non-Banking Financial Companies – Credit Facilities) Amendment Directions, 2026</title>
<link>https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=13790&amp;Mode=0</link><pubDate>Mon, 14 Dec 2026 18:00:00</pubDate></item>
<item><title>Reserve Bank of India (Rural Co-operative Banks – Credit Facilities) – Amendment Directions, 2026</title>
<link>https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=13784&amp;Mode=0</link><pubDate>Thu, 10 Dec 2026 18:00:00</pubDate></item>
<item><title>Master Direction on Digital Lending (old)</title>
<link>https://www.rbi.org.in/old</link><pubDate>Mon, 02 Sep 2024 18:00:00</pubDate></item>
</channel></rss>"""


class Build(unittest.TestCase):
    @unittest.skipUnless(HAVE_YAML, "pip install pyyaml")
    def test_generated_files_are_current(self):
        self.assertEqual(load("build").main(["--check"]), 0)

    @unittest.skipUnless(HAVE_YAML, "pip install pyyaml")
    def test_para_labels(self):
        pl = load("build").para_label
        self.assertEqual(pl("13(1)"), "para 13(1)")
        self.assertEqual(pl("93-97"), "paras 93-97")
        self.assertEqual(pl("10(1)-(3)"), "paras 10(1)-(3)")
        self.assertEqual(pl("Rule 6"), "Rule 6")
        self.assertEqual(pl("direction (iv)"), "direction (iv)")
        self.assertEqual(pl("whole circular"), "(whole circular)")


class RegWatch(unittest.TestCase):
    def test_rss_quirks(self):
        items = regwatch.parse_rss(RSS)
        self.assertEqual(len(items), 3)
        self.assertEqual(items[0]["url"], "https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=13790&Mode=0")
        self.assertEqual(items[0]["published"].utcoffset(), dt.timedelta(hours=5, minutes=30))

    def test_scope_and_age(self):
        now = dt.datetime(2026, 12, 15, tzinfo=dt.timezone.utc)
        out = regwatch.collect(CFG | {"feeds": [CFG["feeds"][0]]}, now=now, fetcher=lambda url: RSS, log=lambda *_: None)
        self.assertEqual([i["url"].split("Id=")[-1] for i in out], ["13790&Mode=0"])  # co-op bank and old item dropped
        self.assertIn("Digital lending (DL-*)", out[0]["areas"])

    def test_word_boundaries(self):
        topics = regwatch.compile_topics(CFG)
        self.assertIsNone(regwatch.classify("Revised maintenance schedule for branches", topics, CFG))
        hits = regwatch.classify("RBI releases Guidance on Model Risk Management and AI", topics, CFG)
        self.assertIn("AI models and agents (AI-*)", hits)

    def test_html_links(self):
        page = '<ul><li><a href="/pdf/UPI_OC_216.pdf">UPI | OC No. 216 | FY 2025-26 | API usage for agentic payments</a></li>' \
               '<li><a href="#top">Top</a></li><li><a href="/about">About us</a></li></ul>'
        items = regwatch.parse_html_links(page, "https://www.npci.org.in/what-we-do/upi/circular")
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["url"], "https://www.npci.org.in/pdf/UPI_OC_216.pdf")
        topics = regwatch.compile_topics(CFG)
        self.assertIn("NPCI and UPI (NP-*)", regwatch.classify(items[0]["title"], topics, CFG))


class Package(unittest.TestCase):
    def test_reproducible_and_clean(self):
        pkg = load("package")
        pkg.main()
        target = REPO / "dist" / "india-fintech-guardrails.skill"
        first = target.read_bytes()
        pkg.main()
        self.assertEqual(first, target.read_bytes())
        names = zipfile.ZipFile(target).namelist()
        self.assertIn("india-fintech-guardrails/SKILL.md", names)
        self.assertNotIn("india-fintech-guardrails/rules/DL-02.md", names)  # rule sources stay in the repo
        ref = zipfile.ZipFile(target).read("india-fintech-guardrails/references/digital-lending.md").decode()
        self.assertIn("### DL-02 · ", ref)
        self.assertIn("**Incorrect.**", ref)
        self.assertFalse([n for n in names if "__pycache__" in n or n.endswith(".pyc")])


if __name__ == "__main__":
    unittest.main()
