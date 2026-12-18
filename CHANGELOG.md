# Changelog

## 0.3.0 — 2026-12-18 · beta

First public release. A beginner's release: one engineer's work, built in the open, not yet reviewed by a compliance professional. Corrections are welcome and credited.

**Python 3.10+.** CI runs on Python 3.10 and 3.13. GitHub's current runners no longer offer 3.9, so 3.9 is no longer tested or claimed.

**Review mode checks "good" hits.** Agent testing showed a review repeating two scanner "good" hits for controls the code never uses. The agent now traces every good hit to the live path and flips it to a bad finding if it is not wired. A regression test was added.

**One file per rule.** Every rule now lives in `rules/<ID>.md`, with its citations in frontmatter and its requirement, fix and (for every BLOCKER) incorrect and correct code in the body. `tools/build.py` generates everything else from those files and `catalog/`: the scanner catalog, each reference file's rules table and full rule details, the source register, a compiled `AGENTS.md` for tools without skill support, `metadata.json`, and every version field. CI fails if a generated file is stale. The catalog the scanner uses is unchanged: same 57 rules, 40 detectors and signals.

**Citations.**
- NPCI UPI API circular confirmed as NPCI/UPI/OC No. 215/2025-26 of 21 May 2025 (addendum 215A), from NPCI's own circular list.
- RBI MRM Guidance 2026: the 1 April 2027 start date is now attributed to RBI press release 2026-2027/1635. The Guidance text itself states no date, and the files now say so.
- CERT-In citations name the direction: (i) clocks, (ii) 6-hour reporting, (iv) 180-day logs.
- One citation format everywhere: "para 13(1)", "paras 93-97", "Rule 6", free text in brackets. The HTML report uses it too.
- Every source records the date it was last verified.

**Maintenance and distribution.**
- Claude Code plugin manifest (`.claude-plugin/plugin.json`), ready for the Claude directory.
- Release workflow: a version tag builds, tests and publishes `india-fintech-guardrails.skill` and `AGENTS.md` to GitHub Releases.
- Regulatory watch: a weekly job reads RBI, NPCI and other official feeds and opens an issue for each relevant new item. No model involved.
- Optional agent workflow: when a maintainer labels an issue `agent-ready`, Claude drafts the rule change as a pull request. A human reviews and merges every change. Off until a key is added.
- Weekly stats: stars, forks, release downloads and (with a token) traffic, appended to `stats/history.csv`.

## 0.2.1 — 2026-12-13

Three bugs found by running the eval cases with and without the skill. Each has a regression test.

- **Scanner missed a region in a variable default.** `variable "region" { default = "us-east-1" }` produced no DL-04 finding, because the detector needed a `region` key on the same line. A CI gate with `--fail-on BLOCKER` passed a borrower-data bucket in a US region. In IaC files, every region-shaped value is now judged, including one inside an endpoint host such as `s3.us-east-1.amazonaws.com`.
- **Comments produced findings.** A manifest documenting "never add android.permission.READ_CONTACTS" raised two false BLOCKERs and failed CI. Comments are now blanked before a bad pattern is matched, keeping line and column numbers. They still count as evidence of a control, so a confirmation gate documented in a docstring is still recognised.
- **Report printed a manual finding twice.** The renderer set a manual finding's message and note to the same string.

Tests run on Python 3.9 and 3.12. These are recall gains and noise cuts with no new findings on the stress-test repos.

## 0.2.0 — 2026-12-13

Repo and safety release. No rule changes.

- New repo layout: the skill lives in `skills/india-fintech-guardrails/` and ships only `SKILL.md`, `scripts/`, `references/`, `assets/` and `LICENSE.txt`. Tests, tools and docs stay at the repo root.
- Claude Code plugin marketplace manifest (`.claude-plugin/marketplace.json`).
- No fake secrets stored on disk. The test fixture builds its demo key at run time.
- `tools/check_skill.py` lints layout, frontmatter, version sync, reference depth, the rule catalog and script safety (stdlib-only imports; no network, shell, eval or exec).
- CI runs the linter, tests, gitleaks and (with a token) Snyk Agent Scan.
- SKILL.md cites from the reference tables, not `rules.json`. Compatibility line lists the supported agents.
- SKILL.md frontmatter is strict YAML (an unquoted `: ` broke `npx skills add`); the linter now checks this. Description trimmed to 512 characters.

Scanner tuning from a stress test on open-source lending and banking repos:

- Secrets (CY-10): ignore test files, translation files, identifiers (`currentPassword`, `E2E_READER_PASSWORD`), file paths and obvious test values. Known key formats still count.
- Test code is skipped by default (`*.spec.ts`, `test_*.py`, `androidTest/`, `e2e/`…); `--include-tests` reports it at lower confidence.
- "Missing control" checks become questions for a human when the repo has no profile. Repos with no Indian fintech signals get questions only.
- Good-practice evidence must come from product code, not tests; UI-copy rules (AI disclosure, grievance, KFS, cooling-off) may use translation files.
- DP-03 ignores sensitive words that only appear inside a fixed log message. CY-03 respects `usedforsecurity=False`.
- iOS add-only photo access (`NSPhotoLibraryAddUsageDescription`) is MEDIUM, not BLOCKER.
- New: AI signals recognise MCP clients and LLM gateways; AI-06 recognises agent tool lists (such as `WRITE_TOOLS = [...]`) and confirmation gates; CY-04 catches Kotlin/Java trust-all `TrustManager` and `HostnameVerifier`.
- Fixed substring matches (`otel` in `noteLabel`, `arize` in `summarizes`, `log` in `Dialog`).

## 0.1.1 — 2026-12-13

- Scanner skips the skill's own folder, so installs under `.github/skills/` or `skills/` no longer report the bundled test fixtures.

## 0.1.0 — 2026-12-12

First public release.

- 57 rules across digital lending, data and privacy, cyber, audit, AI/agents and NPCI/UPI.
- Covers RBI consolidated Credit Facilities Directions 2025 (NBFC and banks), NBFC and Bank Cyber Directions 2026, Payment Authentication Directions 2025, Payment Data Storage, NBFC Outsourcing 2025, DPDP Act and Rules 2025, CERT-In 2022, UIDAI Aadhaar Data Vault, NPCI UPI API rules.
- AI coverage from RBI Model Risk Management Guidance 2026 (3 Dec 2026) and RAAI Guidance 2026 (10 Dec 2026), including agentic AI controls.
- Heuristic scanner (37 detectors, stdlib Python), HTML + Markdown compliance report, catalog validator, regression tests.
- Rules verified against official sources on 2026-12-12.
