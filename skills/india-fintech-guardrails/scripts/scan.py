#!/usr/bin/env python3
"""india-fintech-guardrails scanner.

Heuristic static scan of a repository against the rule catalog in rules.json.
It finds *candidates*. A human or the agent must confirm each one before it is
called a violation. Standard library only (Python 3.10+).

Usage:
  python3 scan.py <repo> [--profile .fintech-guardrails.json] [--out guardrails-findings.json]

Exit code: 0 always (use the JSON). Pass --fail-on BLOCKER to make CI fail.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEV_ORDER = ["BLOCKER", "HIGH", "MEDIUM", "LOW", "INFO"]
CONF_ORDER = ["high", "medium", "low"]

SKIP_DIRS = {
    ".git", "node_modules", "dist", "build", ".venv", "venv", "env", "__pycache__", "vendor",
    "Pods", ".next", ".nuxt", "coverage", "target", "bin", "obj", ".gradle", ".idea", ".vscode",
    ".terraform", "site-packages", ".dart_tool", ".pub-cache", "DerivedData", ".claude", ".cache",
    ".mypy_cache", ".pytest_cache", "out", ".turbo", ".svelte-kit", "bower_components",
}
SKIP_FILES = {
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock", "Pipfile.lock", "composer.lock",
    "Gemfile.lock", "Cargo.lock", "pubspec.lock", "packages.lock.json", "go.sum",
    "guardrails-findings.json", "guardrails-review.json", ".fintech-guardrails.json",
}
TEST_PARTS = {"test", "tests", "__tests__", "spec", "specs", "fixtures", "mocks", "__mocks__", "examples", "sample", "samples", "testdata"}
MAX_BYTES = 1_500_000

INDIA_REGIONS = {
    "ap-south-1", "ap-south-2", "centralindia", "southindia", "westindia", "jioindiacentral", "jioindiawest",
    "asia-south1", "asia-south2", "ap-mumbai-1", "ap-hyderabad-1", "blr1", "in-maa", "in-bom",
}
AZURE_FOREIGN = {
    "eastus", "eastus2", "westus", "westus2", "westus3", "centralus", "northcentralus", "southcentralus",
    "westcentralus", "northeurope", "westeurope", "uksouth", "ukwest", "francecentral", "germanywestcentral",
    "swedencentral", "switzerlandnorth", "norwayeast", "southeastasia", "eastasia", "japaneast", "japanwest",
    "koreacentral", "australiaeast", "australiasoutheast", "canadacentral", "brazilsouth", "uaenorth",
    "southafricanorth", "qatarcentral", "polandcentral", "italynorth", "israelcentral", "mexicocentral",
}
RE_AWS_OCI = re.compile(r"^(us|eu|ap|sa|ca|me|af|il|mx|uk)-(gov-)?(east|west|central|north|south|northeast|southeast|northwest|southwest|[a-z]+)-\d[a-z]?$")
RE_GCP = re.compile(r"^(us|europe|asia|australia|northamerica|southamerica|me|africa)-[a-z]+\d(-[a-z])?$")
RE_REGION_KV = re.compile(r"(?i)\b(region|location|aws_region|default_region|azure_region|gcp_region|availability_zone|zone)\b['\"]?\s*[:=]\s*['\"]?([A-Za-z0-9\-]+)")
RE_RET_KV = re.compile(r"(?i)\b([a-z_]*retention[a-z_]*|retentionInDays|RetentionInDays|days_?to_?retain|retainDays)\b['\"]?\s*[:=]\s*['\"]?(\d+)\s*([dDhH]?)\b")
# A region can also sit in a variable default, a list or a bare value, with no "region" key on the line
# (variable "region" { default = "us-east-1" }). In IaC files, judge every quoted region-shaped literal.
IAC_FILE = re.compile(r"\.(tf|tfvars|hcl|bicep|ya?ml|json|toml|ini|conf|config|env|properties)$")
RE_REGION_LITERAL = re.compile(r"""['"]([a-z]{2,}(?:-[a-z]+)+-\d+[a-z]?|[a-z]{2,}(?:east|west|north|south|central)[a-z]*\d*)['"]""")
# A region also hides inside an endpoint host: "https://s3.us-east-1.amazonaws.com".
RE_REGION_TOKEN = re.compile(r"(?<![a-z0-9-])((?:us|eu|ap|sa|ca|me|af|il|cn)-[a-z]+-\d+[a-z]?)(?![a-z0-9-])")
PLACEHOLDER = re.compile(r"(?i)(xxx|changeme|change_me|your[_\-]?|example|dummy|placeholder|<|\$\{|\{\{|process\.env|os\.environ|getenv|redacted|\*\*\*|todo)")


# Commented-out code is not a deployed control. A manifest that documents "never add
# android.permission.READ_CONTACTS" used to produce a false BLOCKER and break --fail-on in CI.
# Comments are blanked (keeping line numbers and columns) before a bad pattern is matched.
# They are kept for good evidence and for guard clauses, where a comment is legitimate proof.
HASH_COMMENT = {".py", ".rb", ".sh", ".bash", ".yaml", ".yml", ".tf", ".tfvars", ".hcl", ".toml",
                ".ini", ".conf", ".config", ".env", ".properties", ".pl", ".r"}
DASH_COMMENT = {".sql"}


def blank_comments(rel: str, text: str) -> str:
    ext = Path(rel).suffix.lower()
    hashes, dashes = ext in HASH_COMMENT, ext in DASH_COMMENT
    out, i, n = [], 0, len(text)
    block = None  # "xml" | "c"
    while i < n:
        ch = text[i]
        if block:
            end = "-->" if block == "xml" else "*/"
            if text.startswith(end, i):
                out.append(" " * len(end))
                i += len(end)
                block = None
            else:
                out.append("\n" if ch == "\n" else " ")
                i += 1
            continue
        if text.startswith("<!--", i):
            block = "xml"
            out.append("    ")
            i += 4
            continue
        if text.startswith("/*", i):
            block = "c"
            out.append("  ")
            i += 2
            continue
        line_comment = (text.startswith("//", i) and (i == 0 or text[i - 1] != ":")) \
            or (hashes and ch == "#" and (i == 0 or text[i - 1] in " \t\n")) \
            or (dashes and text.startswith("--", i))
        if line_comment:
            while i < n and text[i] != "\n":
                out.append(" ")
                i += 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def load_json(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


TEST_FILE = re.compile(
    r"(^test_.*\.py$|^conftest\.py$|_test\.(py|go|rb|dart|exs?)$|\.(spec|test|e2e|cy)\.[cm]?[jt]sx?$"
    r"|\.stories\.[jt]sx?$|(Test|Tests|Spec|IT)\.(kt|kts|java|swift|cs|scala|groovy)$)"
)
TEST_DIR_EXTRA = {"e2e", "playwright", "cypress", "testing", "it", "test-data", "test_data", "stubs", "fakes"}
I18N_PARTS = {"i18n", "l10n", "locale", "locales", "lang", "langs", "translation", "translations", "messages"}
I18N_FILE = re.compile(r"(\.strings$|\.xliff?$|\.po$|^messages(_[A-Za-z\-]+)?\.properties$)")


def is_test_path(rel: str) -> bool:
    p = Path(rel)
    for part in p.parts[:-1]:
        low = part.lower()
        # tests/, __tests__/, e2e/, and Kotlin/Gradle source sets such as androidTest/, commonTest/, jvmTest/
        if low in TEST_PARTS or low in TEST_DIR_EXTRA or (low.endswith(("test", "tests")) and low not in ("latest", "contest")):
            return True
    return bool(TEST_FILE.search(p.name))


def is_i18n_path(rel: str) -> bool:
    p = Path(rel)
    return any(part.lower() in I18N_PARTS for part in p.parts[:-1]) or bool(I18N_FILE.search(p.name))


COMMENT_STARTS = ("//", "#", "/*", "*", "<!--", "--", ";")
PLAIN_STRING = re.compile(r"""(?<![fF$`])("(?:[^"\\{}$]|\\.)*"|'(?:[^'\\{}$]|\\.)*')""")


def strip_plain_strings(line: str) -> str:
    """Blank out string literals that interpolate nothing, so 'print("Password may echo")' stops matching."""
    return PLAIN_STRING.sub('""', line)


SECRET_VALUE = re.compile(r"[:=]\s*['\"]([^'\"]+)['\"]")
KNOWN_KEY = re.compile(r"(\bsk-(ant-)?[A-Za-z0-9_\-]{20,}|\bAKIA[0-9A-Z]{16}\b|-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----|\brzp_(live|test)_[A-Za-z0-9]{10,})")
FAKE_WORD = re.compile(r"(?i)(test|fake|dummy|sample|example|hidden|mock|demo|secret_?here|password_?here|not_?a_?real)")


def looks_like_secret_value(v: str) -> bool:
    """Reject values that are names, paths, sentences or obvious test data, not credentials."""
    if any(c.isspace() for c in v) or FAKE_WORD.search(v):
        return False
    if v.startswith(("./", "../", "/", "~/", "http://", "https://", "file:", "$", "%", "@")) or v.count("/") >= 2:
        return False
    if re.fullmatch(r"[A-Za-z]+", v) or re.fullmatch(r"[A-Z][A-Z0-9_]*", v) or re.fullmatch(r"[a-z]+([._\-][a-z]+)+", v):
        return False  # identifiers: currentPassword, E2E_READER_PASSWORD, app.secret.name
    classes = sum(bool(re.search(rx, v)) for rx in (r"[a-z]", r"[A-Z]", r"[0-9]", r"[^A-Za-z0-9]"))
    return classes >= 2


SKILL_ROOT = HERE.parent.resolve()


def iter_files(root: Path):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".") or d in {".github"}]
        # never scan this skill's own folder (its test fixtures are deliberately bad)
        dirnames[:] = [d for d in dirnames if (Path(dirpath) / d).resolve() != SKILL_ROOT]
        for fn in filenames:
            if fn in SKIP_FILES or fn.endswith((".min.js", ".map", ".lock", ".png", ".jpg", ".jpeg", ".gif", ".pdf", ".zip", ".jar", ".so", ".dll", ".exe", ".woff", ".woff2", ".ttf", ".ico", ".mp4", ".skill")):
                continue
            p = Path(dirpath) / fn
            try:
                if p.stat().st_size > MAX_BYTES:
                    continue
                with open(p, "rb") as fh:
                    head = fh.read(8192)
                if b"\x00" in head:
                    continue
                text = p.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            yield p.relative_to(root).as_posix(), text


def mask(s: str) -> str:
    s = s.strip()
    s = re.sub(r"\b([A-Z]{5})(\d{4})([A-Z])\b", r"\1****\3", s)  # PAN-like
    s = re.sub(r"\b\d{6,}(\d{4})\b", r"******\1", s)  # long digit runs (Aadhaar/card/account)
    s = re.sub(r"(sk-(?:ant-)?[A-Za-z0-9_\-]{4})[A-Za-z0-9_\-]+", r"\1****", s)
    s = re.sub(r"(AKIA[0-9A-Z]{4})[0-9A-Z]+", r"\1****", s)
    s = re.sub(r"(rzp_(?:live|test)_[A-Za-z0-9]{3})[A-Za-z0-9]+", r"\1****", s)
    s = re.sub(r"((?i:api[_\-]?key|secret|passwd|password|client[_\-]?secret|access[_\-]?token|auth[_\-]?token|private[_\-]?key)['\"]?\s*[:=]\s*['\"][^'\"\s]{3})[^'\"\s]+", r"\1****", s)
    return s[:180] + ("…" if len(s) > 180 else "")


def lower_conf(c: str) -> str:
    i = CONF_ORDER.index(c) if c in CONF_ORDER else 1
    return CONF_ORDER[min(i + 1, 2)]


def classify_region(v: str):
    v = v.strip().lower()
    if not v:
        return None
    base = re.sub(r"-[a-z]$", "", v) if re.search(r"\d-[a-z]$", v) else re.sub(r"(?<=\d)[a-z]$", "", v)
    if base in INDIA_REGIONS or v in INDIA_REGIONS:
        return "india"
    if v in AZURE_FOREIGN or RE_GCP.match(v) or RE_AWS_OCI.match(v):
        return "foreign"
    return None


class Scanner:
    def __init__(self, root: Path, catalog: dict, profile: dict | None, include_tests: bool, cap: int):
        self.root = root
        self.cat = catalog
        self.profile = profile or {}
        self.include_tests = include_tests
        self._code_cache = {}
        self.cap = cap
        self.rules = {r["id"]: r for r in catalog["rules"]}
        self.sources = catalog["sources"]
        self.files = list(iter_files(root))
        self.findings = []
        self.per_rule = {}

    # ---------- applicability ----------
    def code_text(self, rel: str, text: str) -> str:
        """The file with comments blanked, for matching things that must be live to count."""
        if rel not in self._code_cache:
            self._code_cache[rel] = blank_comments(rel, text)
        return self._code_cache[rel]

    def compute_signals(self):
        sig = {}
        products = set(self.profile.get("products", []))
        if self.profile.get("uses_ai"):
            products.add("ai")
        if self.profile.get("handles_aadhaar"):
            products.add("aadhaar")
        for name, s in self.cat["signals"].items():
            rx = re.compile(s["pattern"])
            n = sum(1 for rel, text in self.files if rx.search(text))
            hit = n >= s.get("min_files", 1)
            if products.intersection(s.get("profile_products", [])):
                hit = True
            sig[name] = hit
        self.signals = sig
        self.product_flags = set(products)
        sig_to_product = {"lending": "digital_lending", "payments": "payments", "upi": "upi_psp", "aadhaar": "aadhaar", "llm": "ai"}
        for s, prod in sig_to_product.items():
            if sig.get(s):
                self.product_flags.add(prod)
        if "upi_psp" in self.product_flags:
            self.product_flags.add("payments")

    def rule_applies(self, rule: dict) -> bool:
        et = self.profile.get("entity_type")
        if et and et not in rule["applies_to"]:
            return False
        req = rule.get("requires") or []
        return all(r in self.product_flags for r in req) if req else True

    def in_scope(self) -> bool:
        return bool(self.profile) or any(self.signals.get(k) for k in ("lending", "payments", "upi", "aadhaar"))

    def detector_active(self, d: dict) -> bool:
        if "when" in d and not all(self.signals.get(w) for w in d["when"]):
            return False
        if "when_any" in d and not any(self.signals.get(w) for w in d["when_any"]):
            return False
        return True

    # ---------- emit ----------
    def emit(self, d, rule_id, kind, rel, line, snippet, message, severity=None, confidence=None):
        rule = self.rules[rule_id]
        if not self.rule_applies(rule):
            return
        key = (rule_id, kind)
        if self.per_rule.get(key, 0) >= self.cap:
            return
        self.per_rule[key] = self.per_rule.get(key, 0) + 1
        conf = confidence or d.get("confidence", "medium")
        if kind == "bad" and not self.in_scope():
            conf = "low"  # no profile and no Indian fintech signals: report as questions, not findings
        in_test = bool(rel) and is_test_path(rel)
        if kind == "good" and rel and (in_test or (is_i18n_path(rel) and not d.get("allow_i18n"))):
            return  # good evidence must come from product code or config, not tests or translations
        if kind == "bad" and in_test and not self.include_tests:
            return  # test code does not ship; --include-tests reports it at lower confidence
        if in_test:
            conf = lower_conf(conf)
        sev = "GOOD" if kind == "good" else (severity or d.get("severity") or rule["severity"])
        fid = "F-" + hashlib.sha1(f"{d['id']}|{rule_id}|{kind}|{rel}|{line}".encode()).hexdigest()[:8]
        self.findings.append({
            "id": fid, "rule": rule_id, "detector": d["id"], "kind": kind, "severity": sev,
            "confidence": conf, "status": rule["status"], "area": rule["area"], "title": rule["title"],
            "file": rel, "line": line, "snippet": mask(snippet) if snippet else None,
            "message": message, "fix": rule["fix"], "in_test_path": in_test,
        })

    # ---------- detector kinds ----------
    def run(self):
        self.compute_signals()
        for d in self.cat["detectors"]:
            if not self.detector_active(d):
                continue
            path_rx = re.compile(d["path"]) if "path" in d else None
            files = [(rel, t) for rel, t in self.files if (path_rx is None or path_rx.search(rel))]
            if not self.include_tests and d["kind"] not in ("repo_signal", "good"):
                pass  # test paths are scanned but downgraded in emit()
            getattr(self, "k_" + d["kind"])(d, files)
        return self

    def k_regex(self, d, files, kind="bad"):
        rx = re.compile(d["pattern"])
        unless = re.compile(d["unless"]) if d.get("unless") else None
        per_file_cap = d.get("max_per_file", 10)
        for rel, text in files:
            n = 0
            raw = text.splitlines()
            live = (self.code_text(rel, text) if kind == "bad" else text).splitlines()
            for i, line in enumerate(live, 1):
                if not rx.search(line) or (unless and unless.search(line)):
                    continue
                if d.get("code_only") and not rx.search(strip_plain_strings(line)):
                    continue  # the sensitive word only appears inside a fixed message, not a value
                self.emit(d, d["rule"], kind, rel, i, raw[i - 1], d["message"])
                n += 1
                if n >= per_file_cap:
                    break

    def k_secret(self, d, files):
        rx = re.compile(d["pattern"])
        for rel, text in files:
            if is_i18n_path(rel) or (is_test_path(rel) and not self.include_tests):
                continue  # test fixtures and UI strings are not credentials; gitleaks covers history
            for i, line in enumerate(text.splitlines(), 1):
                m = rx.search(line)
                if not m or PLACEHOLDER.search(m.group(0)):
                    continue
                hit = m.group(0)
                if KNOWN_KEY.search(hit):
                    if FAKE_WORD.search(re.sub(r"^.*?(rzp_(live|test)_|sk-(ant-)?|AKIA)", "", hit)):
                        continue
                else:
                    v = SECRET_VALUE.search(hit)
                    if not v or not looks_like_secret_value(v.group(1)):
                        continue
                self.emit(d, d["rule"], "bad", rel, i, line, d["message"])

    def k_multiline(self, d, files):
        rx = re.compile(d["pattern"], re.S)
        for rel, raw in files:
            text = self.code_text(rel, raw)
            m = rx.search(text)
            if m:
                line = text.count("\n", 0, m.start()) + 1
                self.emit(d, d["rule"], "bad", rel, line, m.group(0).replace("\n", " "), d["message"])

    def k_guarded(self, d, files):
        rx, guard = re.compile(d["pattern"]), re.compile(d["guard"])
        also = re.compile(d["also"]) if d.get("also") else None
        for rel, text in files:
            if also and not also.search(text):
                continue
            live = self.code_text(rel, text).splitlines()
            raw = text.splitlines()
            hits = [(i, raw[i - 1]) for i, l in enumerate(live, 1) if rx.search(l)]
            if not hits:
                continue
            if guard.search(text):
                i, l = hits[0]
                self.emit(d, d["rule"], "good", rel, i, l, d.get("good_message", "Guarded."))
            else:
                for i, l in hits[:10]:
                    self.emit(d, d["rule"], "bad", rel, i, l, d["message"])

    def k_same_file(self, d, files):
        rx, also = re.compile(d["pattern"]), re.compile(d["also"])
        for rel, text in files:
            if not also.search(text):
                continue
            lines = list(enumerate(text.splitlines(), 1))
            both = [(i, l) for i, l in lines if rx.search(l) and also.search(l)]
            first = both or [(i, l) for i, l in lines if rx.search(l)]
            if first:
                i, l = first[0]
                self.emit(d, d["rule"], "bad", rel, i, l, d["message"])

    def k_repo_signal(self, d, files):
        rx = re.compile(d["pattern"])
        if d.get("prefer"):
            pref = re.compile(d["prefer"])
            files = sorted(files, key=lambda ft: not pref.search(ft[0] + "\n" + ft[1][:4000]))
        for rel, text in files:
            if is_test_path(rel) or (is_i18n_path(rel) and not d.get("allow_i18n")):
                continue
            if d.get("path_match") and rx.search(rel):
                self.emit(d, d["rule"], "good", rel, 1, rel, d["good_message"])
                return
            for i, l in enumerate(text.splitlines(), 1):
                if d.get("skip_comments") and l.lstrip().startswith(COMMENT_STARTS):
                    continue
                if rx.search(l):
                    self.emit(d, d["rule"], "good", rel, i, l, d["good_message"])
                    return
        if self.profile:
            self.emit(d, d["rule"], "bad", None, None, None, d["message"], severity=d.get("absent_severity"))
        else:
            # Without a profile we do not know this repo's role (borrower app, LMS, back office),
            # so a missing control is a question for a human, not a finding.
            self.emit(d, d["rule"], "bad", None, None, None,
                      d["message"] + " No repo profile, so this may live in another system: confirm where.",
                      severity=d.get("absent_severity"), confidence="low")

    def k_good(self, d, files):
        rx = re.compile(d["pattern"])
        for rel, text in files:
            for i, l in enumerate(text.splitlines(), 1):
                if rx.search(l):
                    self.emit(d, d["rule"], "good", rel, i, l, d["message"])
                    return

    def k_region(self, d, files):
        rule = "DL-04" if self.signals.get("lending") else "DP-01"
        good_done = False
        for rel, raw in files:
            text = self.code_text(rel, raw)
            iac = bool(IAC_FILE.search(rel))
            for i, l in enumerate(text.splitlines(), 1):
                seen = set()
                for m in RE_REGION_KV.finditer(l):
                    seen.add(m.group(2).strip().lower())
                    key_c = classify_region(m.group(2))
                    if key_c == "foreign":
                        msg = d["message"] + " Confirm no customer, lending or payment data is stored or processed there (e.g. CDN certs are fine)."
                        self.emit(d, rule, "bad", rel, i, l, msg)
                    elif key_c == "india" and not good_done:
                        self.emit(d, rule, "good", rel, i, l, d["good_message"])
                        good_done = True
                if not iac:
                    continue
                for m in list(RE_REGION_LITERAL.finditer(l)) + list(RE_REGION_TOKEN.finditer(l)):
                    v = m.group(1).strip().lower()
                    if v in seen:
                        continue  # already judged through its key on this line
                    seen.add(v)
                    c = classify_region(v)
                    if c == "foreign":
                        self.emit(d, rule, "bad", rel, i, l, d["message"] +
                                  " Found as a region value with no region key on the line (for example a variable default):"
                                  " confirm which resources use it and what data they hold.")
                    elif c == "india" and not good_done:
                        self.emit(d, rule, "good", rel, i, l, d["good_message"])
                        good_done = True

    def k_retention(self, d, files):
        for rel, raw in files:
            lines = self.code_text(rel, raw).splitlines()
            for i, l in enumerate(lines, 1):
                for m in RE_RET_KV.finditer(l):
                    window = " ".join(lines[max(0, i - 7):i]).lower() + rel.lower()
                    if "log" not in window and "audit" not in window:
                        continue
                    days = int(m.group(2))
                    if m.group(3).lower() == "h":
                        days = days // 24
                    if days == 0:
                        continue
                    if days < 180:
                        self.emit(d, d["rule"], "bad", rel, i, l, f"Log retention {days} days: below CERT-In 180 days (and DPDP 1 year from 13 May 2027).", severity="HIGH", confidence="high")
                    elif days < 365:
                        self.emit(d, d["rule"], "bad", rel, i, l, f"Log retention {days} days: meets CERT-In 180 days but not DPDP Rule 6 one year (from 13 May 2027).", severity="MEDIUM", confidence="high")
                    else:
                        self.emit(d, d["rule"], "good", rel, i, l, d["good_message"])

    # ---------- output ----------
    def manual_checks(self):
        detected = {d["rule"] for d in self.cat["detectors"]}
        out = []
        for r in self.cat["rules"]:
            if not self.rule_applies(r):
                continue
            if r["check"] in ("process", "design") or r["id"] not in detected:
                out.append(r["id"])
        return out

    def result(self, rules_path):
        def sk(f):
            sev = SEV_ORDER.index(f["severity"]) if f["severity"] in SEV_ORDER else 9
            return (f["kind"] != "bad", sev, CONF_ORDER.index(f["confidence"]), f["rule"], f["file"] or "", f["line"] or 0)
        self.findings.sort(key=sk)
        applicable = [r["id"] for r in self.cat["rules"] if self.rule_applies(r)]
        return {
            "tool": "india-fintech-guardrails",
            "catalog_version": self.cat["version"],
            "catalog_verified": self.cat["verified"],
            "scanned_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "root": self.root.name,
            "profile": self.profile or None,
            "profile_source": "file" if self.profile else "none (assumed NBFC/bank; product flags from code signals)",
            "signals": self.signals,
            "in_scope": self.in_scope(),
            "scope_note": None if self.in_scope() else
                "No repo profile and no Indian lending, payments, UPI or Aadhaar code found. "
                "Generic findings are listed for a human to verify, not as breaches.",
            "product_flags": sorted(self.product_flags),
            "files_scanned": len(self.files),
            "applicable_rules": applicable,
            "manual_checks": self.manual_checks(),
            "findings": self.findings,
            "rules_file": str(rules_path),
        }


def main(argv=None):
    ap = argparse.ArgumentParser(description="Scan a repo against India fintech guardrails.")
    ap.add_argument("root")
    ap.add_argument("--profile", help="Path to .fintech-guardrails.json (default: <root>/.fintech-guardrails.json if present)")
    ap.add_argument("--out", default="guardrails-findings.json")
    ap.add_argument("--rules", default=str(HERE / "rules.json"))
    ap.add_argument("--cap", type=int, default=25, help="Max findings per rule and kind")
    ap.add_argument("--include-tests", action="store_true", help="Also report findings in test code (at lower confidence)")
    ap.add_argument("--fail-on", choices=SEV_ORDER, help="Exit 1 if any bad finding at or above this severity")
    a = ap.parse_args(argv)

    root = Path(a.root).resolve()
    if not root.is_dir():
        sys.exit(f"Not a directory: {root}")
    prof_path = Path(a.profile) if a.profile else root / ".fintech-guardrails.json"
    profile = load_json(prof_path) if prof_path.exists() else None
    cat = load_json(a.rules)
    res = Scanner(root, cat, profile, a.include_tests, a.cap).run().result(a.rules)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2, ensure_ascii=False)

    bad = [x for x in res["findings"] if x["kind"] == "bad"]
    good = [x for x in res["findings"] if x["kind"] == "good"]
    by = {s: len({x["rule"] for x in bad if x["severity"] == s}) for s in SEV_ORDER}
    print(f"Scanned {res['files_scanned']} files in {res['root']}. Signals: " + ", ".join(k for k, v in res["signals"].items() if v))
    print("Issues by rule: " + ", ".join(f"{k} {v}" for k, v in by.items() if v) + f" | good: {len({x['rule'] for x in good})} | manual checks: {len(res['manual_checks'])}")
    print(f"Wrote {a.out}")
    if a.fail_on:
        lim = SEV_ORDER.index(a.fail_on)
        if any(SEV_ORDER.index(x["severity"]) <= lim for x in bad if x["severity"] in SEV_ORDER and x["confidence"] != "low"):
            sys.exit(1)


if __name__ == "__main__":
    main()
