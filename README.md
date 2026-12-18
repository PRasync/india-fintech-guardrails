# india-fintech-guardrails

[![ci](https://github.com/PRasync/india-fintech-guardrails/actions/workflows/ci.yml/badge.svg)](https://github.com/PRasync/india-fintech-guardrails/actions/workflows/ci.yml)
[![security](https://github.com/PRasync/india-fintech-guardrails/actions/workflows/security.yml/badge.svg)](https://github.com/PRasync/india-fintech-guardrails/actions/workflows/security.yml)
[![release](https://img.shields.io/github/v/release/PRasync/india-fintech-guardrails?label=release)](https://github.com/PRasync/india-fintech-guardrails/releases)
![status](https://img.shields.io/badge/status-beta-orange)
![license](https://img.shields.io/badge/license-MIT-blue)

An agent skill that teaches coding agents the Indian fintech rulebook: RBI, NPCI, DPDP, CERT-In and UIDAI.

Most agents already write sound code. What they get wrong is the rule: which direction is in force, which paragraph, and whether it binds you today. This skill fills that gap for NBFCs, banks, digital lenders and the teams that build for them.

- **Guard.** Warns while you code, for example when a loan app asks for contacts or a borrower-data bucket sits outside India, and proposes the compliant fix.
- **Design.** Shapes AI agents, chatbots and data flows before you build them: human approval for money moves, numbers from systems of record, India-hosted data.
- **Review.** Writes a compliance check report: top fixes, what's good, what's bad, and what a human must verify. Every item cites the paragraph and says whether it is binding, guidance, voluntary, upcoming or watch.

> **Beta: a beginner's release.** Built in the open by one engineer who works in fintech, and not yet reviewed by a compliance professional. If a rule, paragraph or date is wrong, [open an issue](https://github.com/PRasync/india-fintech-guardrails/issues/new/choose); corrections are credited in the changelog. Engineering guidance, not legal advice.

## Install

| Tool | Command |
|---|---|
| Most agents (Claude Code, Codex, Copilot, Cursor, Gemini CLI, Kiro, OpenCode) | `npx skills add PRasync/india-fintech-guardrails` |
| Claude Code plugin | `/plugin marketplace add PRasync/india-fintech-guardrails`, then `/plugin install india-fintech-guardrails@india-fintech-guardrails` |
| GitHub CLI | `gh skill install PRasync/india-fintech-guardrails skills/india-fintech-guardrails/SKILL.md` |
| Gemini CLI | `gemini skills install https://github.com/PRasync/india-fintech-guardrails --path skills/india-fintech-guardrails` |
| Kiro | Import a skill from GitHub with the folder URL `…/tree/main/skills/india-fintech-guardrails` |
| Claude.ai, ChatGPT | Download [`india-fintech-guardrails.skill`](https://github.com/PRasync/india-fintech-guardrails/releases/latest/download/india-fintech-guardrails.skill) and upload it where you manage skills |
| Tools without skills (Amazon Q rules, Copilot instructions, Cursor rules) | Use [`AGENTS.md`](skills/india-fintech-guardrails/AGENTS.md): every rule compiled into one file |

Cost: about 140 tokens per session until the skill is used, about 1.8k when it runs.

## Use

Just work. In a lending or banking repo the skill starts on its own. Or ask:

- "Review this repo for RBI and DPDP compliance and give me the report."
- "Design an AI agent that handles EMI restructuring requests for our NBFC."
- "Add a refer-a-friend feature to the loan app." (watch it steer you away from contact-list access)

Add a profile at your repo root so every run knows who you are:

```json
{"entity_type": "nbfc", "nbfc_layer": "ML", "products": ["digital_lending"], "uses_ai": true}
```

Without a profile, "missing control" checks come back as questions, not findings: the control may live in another system.

Run the scanner on its own, or in CI:

```bash
python3 skills/india-fintech-guardrails/scripts/scan.py path/to/repo --out guardrails-findings.json --fail-on BLOCKER
python3 skills/india-fintech-guardrails/scripts/render_report.py guardrails-findings.json --out compliance-report
```

## What it checks

| Area | Rules | Examples |
|---|---|---|
| Digital lending | DL-01…15 | No contacts, call-log or media access; data on Indian servers; KFS before e-sign; no pool accounts; no automatic limit increase |
| Data and privacy | DP-01…08 | Payment data in India; Aadhaar only in a vault, never hashed as a key; no PII in logs or URLs; DPDP breach notice |
| Cyber | CY-01…13 | 6-hour reporting; secure SDLC; strong crypto; no TLS bypass; MFA; VA/PT; payment authentication |
| Audit | AU-01…03 | Tamper-evident audit trail; 180-day and 1-year retention; clocks on NIC/NPL |
| AI and agents | AI-01…16 | Inventory and tiering; AI disclosure and a human option; kill switch; agent tools behind approval; traces; prompt injection; numbers never from model text |
| NPCI and UPI | NP-01…02 | API limits under OC No. 215/2025-26; agentic UPI watch item |

Each rule is one file in [`rules/`](rules/), with its requirement, fix and citations; every BLOCKER rule has incorrect and correct code. The build compiles them into the skill's reference files and into [`AGENTS.md`](skills/india-fintech-guardrails/AGENTS.md). Sources, reference numbers and the date each was last verified are in [`references/sources.md`](skills/india-fintech-guardrails/references/sources.md).

## How it works

1. **Applicability.** Entity type (NBFC layer, bank, LSP, vendor) and products switch rules on.
2. **Guard, Design or Review.** The agent warns as you code, builds controls into designs, or reviews a whole repo.
3. **Scanner.** 40 offline detectors in standard-library Python find candidates, not verdicts: manifests, cloud regions, log retention, crypto, secrets, Aadhaar handling, agent tools, LLM endpoints.
4. **Report.** The agent confirms or rejects each candidate in context and renders a self-contained HTML and Markdown report.

## How it is tested

- **Blind-tested** with and without the skill on the same model and prompts, graded by a separate model that did not know which answer was which. The skill helps most with citing the right rule. It does not make code compliant on its own.
- **Tests** on Python 3.10 and 3.13: a planted-bad loan app, a well-built one, and a regression test for every false positive and miss found so far.
- **Security**: Cisco Skill Scanner (strict, static and behavioral) reports **SAFE, 0 findings**. gitleaks runs on every push. No credential-shaped strings are stored in the repo; tests assemble them at run time.

## Kept current

A weekday job reads RBI, NPCI, UIDAI, MeitY and CERT-In pages and opens an issue for each relevant new item. A maintainer triages it; Claude can draft the rule change as a pull request; a human reviews every change before release. See [docs/AUTOMATION.md](docs/AUTOMATION.md).

## Scope

NBFCs and commercial banks, and the LSPs and vendors that work for them. Not yet: payment aggregators, PPIs, card tokenisation, account aggregators, co-lending, co-operative banks, SEBI, IRDAI, PFRDA.

## Contributing

Rule corrections, examples for HIGH rules and new detectors are the most useful help. Cite only what you read on the official site. See [CONTRIBUTING.md](CONTRIBUTING.md), [AGENTS.md](AGENTS.md) and [SECURITY.md](SECURITY.md).

## License

MIT © 2026 Prasanna R
