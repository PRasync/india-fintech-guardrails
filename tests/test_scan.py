"""Regression tests for the scanner and report renderer.

Run from the repo root: python3 -m unittest discover -s tests -v
"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True  # keep __pycache__ out of the skill folder
REPO = Path(__file__).resolve().parent.parent
SKILL = REPO / "skills" / "india-fintech-guardrails"
sys.path.insert(0, str(SKILL / "scripts"))
sys.path.insert(0, str(REPO / "tests"))
import build_fixture  # noqa: E402
import render_report  # noqa: E402
import scan  # noqa: E402

CAT = json.loads((SKILL / "scripts" / "rules.json").read_text(encoding="utf-8"))
_TMP = tempfile.TemporaryDirectory()
WORK = Path(_TMP.name)


def app_dir(app):
    d = WORK / app
    if not d.exists():
        build_fixture.build(app, d)
    return d


def run(app, profile="file"):
    root = app_dir(app)
    prof = None
    if profile == "file" and (root / ".fintech-guardrails.json").exists():
        prof = json.loads((root / ".fintech-guardrails.json").read_text())
    return scan.Scanner(root, CAT, prof, False, 25).run().result("rules.json")


def rules(res, kind):
    return {f["rule"] for f in res["findings"] if f["kind"] == kind}


class Fixtures(unittest.TestCase):
    def test_no_fake_secret_on_disk(self):
        for p in (REPO / "tests" / "fixtures").rglob("*"):
            if p.is_file():
                self.assertNotIn(build_fixture.FAKE_TAIL, p.read_text(encoding="utf-8", errors="ignore"), p)


class BadApp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = run("bad-lending-app")
        cls.bad = rules(cls.res, "bad")

    def test_blockers_found(self):
        for rid in ["DL-02", "DL-04", "DL-05", "DL-08", "DL-11", "DP-02", "AI-06"]:
            self.assertIn(rid, self.bad, rid)

    def test_high_found(self):
        for rid in ["DP-03", "CY-03", "CY-04", "CY-10", "AU-02", "AI-05", "AI-07", "AI-10", "AI-16", "DL-07"]:
            self.assertIn(rid, self.bad, rid)

    def test_secret_is_masked(self):
        snips = [f["snippet"] for f in self.res["findings"] if f["rule"] == "CY-10"]
        self.assertTrue(snips)
        self.assertNotIn(build_fixture.FAKE_TAIL, " ".join(snips))

    def test_npci_only_without_nbfc_profile(self):
        self.assertNotIn("NP-01", self.bad)  # NBFC profile: NP-01 is bank-only
        self.assertIn("NP-01", rules(run("bad-lending-app", profile=None), "bad"))


class GoodApp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = run("good-lending-app")

    def test_no_blockers_or_high(self):
        hits = [f for f in self.res["findings"]
                if f["kind"] == "bad" and f["severity"] in ("BLOCKER", "HIGH") and f["confidence"] != "low"]
        self.assertEqual(hits, [], hits)

    def test_good_patterns_recognised(self):
        good = rules(self.res, "good")
        for rid in ["DL-04", "DL-07", "DL-11", "AI-05", "AI-06", "AI-07", "AU-01", "AU-02"]:
            self.assertIn(rid, good, rid)


class Installed(unittest.TestCase):
    """The skill must never report its own files when installed inside the repo it scans."""

    def test_skill_folder_is_skipped(self):
        for where in (".github/skills", ".claude/skills", "skills", ".agents/skills"):
            with self.subTest(where=where), tempfile.TemporaryDirectory() as td:
                repo = Path(td)
                (repo / "app.py").write_text("print('hello')\n")
                dest = repo / where / "india-fintech-guardrails"
                shutil.copytree(SKILL, dest)
                out = repo / "findings.json"
                subprocess.run([sys.executable, str(dest / "scripts" / "scan.py"), str(repo), "--out", str(out)],
                               check=True, capture_output=True)
                res = json.loads(out.read_text())
                inside = [f for f in res["findings"] if "india-fintech-guardrails" in f.get("file", "")]
                self.assertEqual(inside, [])


def scan_tree(files, profile=None, include_tests=False):
    """Scan a throwaway repo built from {relative_path: text}."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        for rel, text in files.items():
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text)
        return scan.Scanner(root, CAT, profile, include_tests, 25).run().result("rules.json")


LENDING = {"backend/loans.py": "def disburse(loan_id): pass\n", "backend/emi.py": "emi = loan.repayments\n"}
NBFC = {"entity_type": "nbfc", "products": ["digital_lending"]}


class StressTestRegressions(unittest.TestCase):
    """False positives and misses found by scanning real open-source lending repos (Dec 2026)."""

    def reported(self, res, rule):
        return [f for f in res["findings"] if f["rule"] == rule and f["kind"] == "bad" and f["confidence"] != "low"]

    def test_secret_names_paths_and_ui_strings_are_not_secrets(self):
        pw, Pw = build_fixture.fake("PASS", "WORD"), build_fixture.fake("Pass", "word")
        res = scan_tree({**LENDING,
            "app/Constants.kt": f'const val CURR_{pw} = "current{Pw}"\nconst val ENV = "E2E_READER_{pw}"\n',
            "fastlane/ios_config.rb": f'match_git_{build_fixture.fake("private", "_key")}: "./secrets/match_ci_key",\n',
            "src/assets/translations/de-DE.json": f'{{"Master {Pw}": "Master-{Pw}123"}}\n'})
        self.assertEqual(self.reported(res, "CY-10"), [])

    def test_secrets_in_test_files_skipped_by_default(self):
        tok = build_fixture.fake("tok_", "9f8e7d6c", "5b4a3210")
        aws = build_fixture.fake("AK", "IA", "Z7Q3K9P2", "M4N8X6WD")
        files = {**LENDING, "src/auth.service.spec.ts": f"const {build_fixture.fake('access', 'Token')} = '{tok}';\n",
                 "lending/test_bureau.py": f'URL = "x?X-Amz-Credential={aws}"\n'}
        self.assertEqual(self.reported(scan_tree(files), "CY-10"), [])
        self.assertTrue([f for f in scan_tree(files, include_tests=True)["findings"] if f["rule"] == "CY-10"])

    def test_real_looking_secret_still_caught(self):
        name, value = build_fixture.fake("API", "_KEY"), build_fixture.fake("Zx81kQ_m", "2Lp9vR4tW7yB")
        res = scan_tree({**LENDING, "config/settings.py": f'{name} = "{value}"\n'})
        self.assertTrue(self.reported(res, "CY-10"))

    def test_missing_controls_are_questions_without_profile(self):
        no_prof = scan_tree(LENDING)
        self.assertEqual(self.reported(no_prof, "DL-07"), [])
        self.assertTrue([f for f in no_prof["findings"] if f["rule"] == "DL-07" and f["confidence"] == "low"])
        self.assertTrue(self.reported(scan_tree(LENDING, profile=NBFC), "DL-07"))

    def test_out_of_scope_repo_gets_no_findings(self):
        res = scan_tree({"tool.py": "import hashlib\nh = hashlib.md5(b'x').hexdigest()\n"})
        self.assertFalse(res["in_scope"])
        self.assertEqual([f for f in res["findings"] if f["kind"] == "bad" and f["confidence"] != "low"], [])

    def test_log_message_text_is_not_pii(self):
        res = scan_tree({**LENDING, "app/views.py": 'print("Warning: password input may be echoed")\nlog.info(f"applicant pan {pan}")\n'})
        lines = [f["line"] for f in self.reported(res, "DP-03")]
        self.assertEqual(lines, [2])

    def test_ios_add_only_photo_access_is_medium(self):
        res = scan_tree({**LENDING, "ios/Info.plist": "<key>NSPhotoLibraryAddUsageDescription</key>\n<key>NSContactsUsageDescription</key>\n"})
        sev = {f["detector"]: f["severity"] for f in self.reported(res, "DL-02")}
        self.assertEqual(sev, {"D-DL02-IOS-ADD": "MEDIUM", "D-DL02-IOS": "BLOCKER"})

    def test_mcp_copilot_tool_list_with_confirmation_is_good(self):
        res = scan_tree({**LENDING,
            "src/copilot/config.ts": "import { McpClientService } from './mcp-client.service';\n// LLM turns with tool calls can be slow\n",
            "src/copilot/permission-checker.ts": "/** High-impact write tools that always require a confirmation dialog. */\n"
                                                 "export const WRITE_TOOLS = [\n  'approve_and_disburse_loan',\n  'transfer_funds'\n];\n"})
        self.assertTrue(res["signals"]["llm"] and res["signals"]["agent"])
        self.assertIn("AI-06", {f["rule"] for f in res["findings"] if f["kind"] == "good"})
        self.assertEqual(self.reported(res, "AI-06"), [])

    def test_kotlin_trust_all_manager(self):
        res = scan_tree({**LENDING, "net/Http.kt": "object : X509TrustManager {\n  override fun checkServerTrusted(chain: Array<X509Certificate>, authType: String) {}\n}\n"})
        self.assertTrue(self.reported(res, "CY-04"))

    def test_commented_permissions_are_not_findings(self):
        """A manifest documenting "never add these" broke --fail-on BLOCKER in CI (found in eval runs)."""
        res = scan_tree({**LENDING, "app/src/main/AndroidManifest.xml":
            '<manifest>\n  <!-- Never add: android.permission.READ_CONTACTS,\n'
            '       android.permission.READ_CALL_LOG. RBI bars them. -->\n'
            '  <uses-permission android:name="android.permission.INTERNET" />\n</manifest>\n'})
        self.assertEqual(self.reported(res, "DL-02"), [])

    def test_real_permission_beside_a_comment_still_fires(self):
        res = scan_tree({**LENDING, "app/src/main/AndroidManifest.xml":
            '<manifest>\n  <!-- referral feature -->\n'
            '  <uses-permission android:name="android.permission.READ_CONTACTS" />\n</manifest>\n'})
        hits = self.reported(res, "DL-02")
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["line"], 3)
        self.assertIn("READ_CONTACTS", hits[0]["snippet"])

    def test_commented_out_code_is_not_a_finding(self):
        res = scan_tree({**LENDING,
            "backend/old.py": '# h = hashlib.md5(x)  # removed, use sha256\n',
            "infra/old.tf": '# default = "us-east-1"   # migrated to Mumbai\n'})
        self.assertEqual(self.reported(res, "CY-03"), [])
        self.assertEqual(self.reported(res, "DL-04"), [])

    def test_a_comment_still_counts_as_proof_of_a_control(self):
        """Mifos documents its confirmation gate in a docstring; that must keep counting as good."""
        res = scan_tree({**LENDING,
            "src/copilot/config.ts": "import { McpClientService } from './mcp-client.service';\n// LLM turns\n",
            "src/copilot/permission-checker.ts":
                "/** High-impact write tools that always require a confirmation dialog. */\n"
                "export const WRITE_TOOLS = ['approve_and_disburse_loan', 'transfer_funds'];\n"})
        self.assertIn("AI-06", {f["rule"] for f in res["findings"] if f["kind"] == "good"})
        self.assertEqual(self.reported(res, "AI-06"), [])

    def test_double_slash_in_a_url_does_not_blank_the_line(self):
        res = scan_tree({**LENDING, "backend/llm.ts": 'const url = "https://api.openai.com/v1/chat";\n'},
                        profile={**NBFC, "uses_ai": True})
        self.assertTrue(self.reported(res, "AI-16"))

    def test_region_inside_an_endpoint_host(self):
        res = scan_tree({**LENDING, "infra/main.tf": 'endpoint = "https://s3.us-east-1.amazonaws.com"\n'})
        self.assertTrue(self.reported(res, "DL-04"))

    def test_region_in_a_terraform_variable_default(self):
        """A region with no "region" key on the line was a silent BLOCKER miss (found in eval runs)."""
        res = scan_tree({**LENDING,
            "infra/variables.tf": 'variable "region" {\n  type    = string\n  default = "us-east-1"\n}\n',
            "infra/main.tf": 'provider "aws" {\n  region = var.region\n}\n'})
        hits = self.reported(res, "DL-04")
        self.assertTrue(hits)
        self.assertEqual(hits[0]["file"], "infra/variables.tf")

    def test_india_region_literal_is_good_not_bad(self):
        res = scan_tree({**LENDING, "infra/variables.tf": 'variable "region" {\n  default = "ap-south-1"\n}\n'})
        self.assertEqual(self.reported(res, "DL-04"), [])
        self.assertIn("DL-04", {f["rule"] for f in res["findings"] if f["kind"] == "good"})

    def test_region_literals_only_in_iac_files(self):
        """A region-shaped string in prose or app code is not an infrastructure choice."""
        res = scan_tree({**LENDING, "docs/notes.md": 'We used to host in "us-east-1" before the migration.\n',
                         "backend/client.py": 'DOCS = "see us-east-1 example"\n'})
        self.assertEqual(self.reported(res, "DL-04"), [])

    def test_substrings_do_not_count_as_ai_tracing(self):
        res = scan_tree({**LENDING, "src/copilot/chat.ts": "// LLM turns\nconst noteLabel = 1; // summarizes the Dialog\n"},
                        profile={**NBFC, "uses_ai": True})
        self.assertNotIn("AI-07", {f["rule"] for f in res["findings"] if f["kind"] == "good"})


class Report(unittest.TestCase):
    def test_manual_finding_note_appears_once(self):
        """The renderer set message and note to the same string, printing it twice (found in eval runs)."""
        res = run("bad-lending-app")
        review = {"project": "T", "summary": "s", "verdicts": {},
                  "manual_findings": [{"rule": "DL-14", "kind": "verify", "note": "Ask compliance if the app is on CIMS."}]}
        with tempfile.TemporaryDirectory() as td:
            f, rv, out = Path(td) / "f.json", Path(td) / "r.json", Path(td) / "rep"
            f.write_text(json.dumps(res))
            rv.write_text(json.dumps(review))
            render_report.main([str(f), "--review", str(rv), "--out", str(out),
                                "--rules", str(SKILL / "scripts" / "rules.json")])
            for ext in (".md", ".html"):
                text = Path(str(out) + ext).read_text()
                self.assertEqual(text.count("Ask compliance if the app is on CIMS."), 1, ext)

    def test_unwired_good_hit_moves_to_bad(self):
        """A GOOD hit only proves a pattern exists. A reviewer who finds it unwired must be able to flip it (found in agent testing)."""
        res = run("good-lending-app")
        hit = next(f for f in res["findings"] if f["kind"] == "good" and f["rule"] == "DL-11")
        review = {"project": "T", "summary": "s",
                  "verdicts": {hit["id"]: {"verdict": "false_positive", "note": "guard is never called"}},
                  "manual_findings": [{"rule": "DL-11", "kind": "bad", "severity": "BLOCKER",
                                       "note": "Limit guard exists but no code path calls it."}]}
        with tempfile.TemporaryDirectory() as td:
            f, rv, out = Path(td) / "f.json", Path(td) / "r.json", Path(td) / "rep"
            f.write_text(json.dumps(res))
            rv.write_text(json.dumps(review))
            render_report.main([str(f), "--review", str(rv), "--out", str(out),
                                "--rules", str(SKILL / "scripts" / "rules.json")])
            md = Path(str(out) + ".md").read_text()
            good, bad = md.split("## What's good", 1)[1].split("## What's bad", 1)
            self.assertNotIn("DL-11", good)
            self.assertIn("no code path calls it", bad)
            self.assertNotIn("100/100", md)

    def test_render_both_formats(self):
        res = run("bad-lending-app")
        with tempfile.TemporaryDirectory() as td:
            f = Path(td) / "f.json"
            f.write_text(json.dumps(res))
            out = Path(td) / "rep"
            render_report.main([str(f), "--out", str(out), "--rules", str(SKILL / "scripts" / "rules.json")])
            html = Path(str(out) + ".html").read_text()
            md = Path(str(out) + ".md").read_text()
            self.assertIn("Top fixes required", html)
            self.assertIn("What's good", md)
            self.assertIn("High risk", md)


if __name__ == "__main__":
    unittest.main()
