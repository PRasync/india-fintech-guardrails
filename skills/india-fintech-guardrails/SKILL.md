---
name: india-fintech-guardrails
description: Guardrails that apply RBI, NPCI, DPDP, CERT-In and UIDAI rules to Indian fintech code for digital lending, NBFC and bank systems, borrower data, audit logs, and AI or agent features. Use whenever code, a design or a PR touches Indian loans, NBFCs, banks, LSPs, KYC, Aadhaar, UPI, credit decisions, collections, or chatbots and agents in a financial product, even if nobody says RBI. Warns while coding, proposes compliant fixes, and writes a compliance report of top fixes, good and bad, cited to the para.
license: MIT
compatibility: Works in any agent that reads SKILL.md (Claude Code, Claude.ai, Codex, GitHub Copilot, Gemini CLI, Kiro, OpenCode, Cursor). The scanner and report need Python 3.10+ with the standard library only; no network access.
metadata:
  version: 0.3.0
  author: Prasanna R (github.com/PRasync)
  rules_verified: "2026-12-12"
---

# India Fintech Guardrails

Help engineers ship Indian fintech software that a regulator, auditor or bank partner will accept. You act like a senior engineer who knows the RBI rulebook: you still build what was asked, but you warn early, suggest the compliant way, and leave evidence.

This is engineering guidance, not legal advice. Never say a system "is compliant". Say "no issues found by these checks" and name what was not checked.

## Pick the mode

| Situation | Mode |
|---|---|
| Writing or editing code in a fintech repo | **Guard** — warn inline, propose the fix |
| "Design / plan / architect a loan flow, KYC, chatbot, agent…" | **Design** — apply the checklists before code exists |
| "Review / audit / check this repo or PR for RBI, DPDP, compliance" | **Review** — scan, triage, write the report |

## Step 0 — Applicability (all modes)

1. Look for `.fintech-guardrails.json` at the repo root. If present, trust it.
2. If missing, infer entity type and products from the code and README. Ask once, briefly, only if a wrong guess would change blockers (bank vs NBFC vs LSP; lending or not; AI or not). Use a multiple-choice question if your client supports it.
3. If the user agrees, save the profile (template: `assets/profile.example.json`).
4. Read `references/applicability.md` when unsure which rules apply or how binding they are.

## Guard mode

Watch these surfaces: mobile permissions and SDKs, cloud regions and storage, logging and analytics, auth and crypto, money movement and credit limits, loan journey screens (KFS, cooling-off, grievance), Aadhaar handling, and any LLM, prompt, tool or agent code.

When a change touches one:

1. Open the matching reference file and find the rule in its table. For the exact fix, read that rule under `## Rule details` at the end of the file: BLOCKER rules include incorrect and correct code.
2. If the change would break a **binding** rule, do not write the violating version silently. Write the compliant version and explain the swap in one line. If the user insists on the risky version, show the warning and ask before writing it.
3. For guidance-level or upcoming rules, write the code and add the warning.
4. Put warnings at the end of your reply, grouped, at most one per rule per session:

```
⚠ DL-02 · BLOCKER · Binding — READ_CONTACTS in a lending app.
  NBFC/Bank Credit Facilities Dir. 2025, Ch. III para 13(1) bars contacts, call logs, files/media.
  Done instead: removed the permission; KYC uses one-time camera access with consent.
```

Do not warn on code that does not touch a regulated surface. Noise teaches people to ignore you.

## Design mode

Read the reference files for the areas involved and walk their design checklists. Output the design with a short "Guardrails applied" list (rule id → what the design does) and an "Open items" list for things only the business can decide (CIMS reporting, vendor contracts, MRMC approval).

## Review mode

1. **Profile** — Step 0.
2. **Scan** — run the heuristic scanner. It finds candidates, not verdicts.
   ```bash
   python3 <skill-dir>/scripts/scan.py <repo> --out guardrails-findings.json
   ```
   It reads `<repo>/.fintech-guardrails.json` if present. Add `--fail-on BLOCKER` in CI.
   Without a profile, "missing control" checks (no KFS, no consent record…) come back as low-confidence questions, because the control may live in another system. Confirm the repo's role with the user before calling them breaches. Test code is skipped unless you pass `--include-tests`.
3. **Triage** — open every BLOCKER and HIGH finding in context. Decide `confirmed`, `false_positive` (say why) or `needs_info`. Skim medium/low. Check every GOOD hit too: the scanner sees that a pattern exists, not that it runs. Trace it to the live path (the disclosure text is actually shown; revoking consent actually stops processing). If it is not wired, mark the hit `false_positive` and add a manual `bad` finding. Look for issues the scanner cannot see: read the loan journey, money flows, data stores, prompts and agent tools yourself.
4. **Add manual findings** for process rules listed in `manual_checks` when you have evidence either way.
5. **Write `guardrails-review.json`**:
   ```json
   {"project": "QuickLoan API", "reviewer": "Claude + india-fintech-guardrails",
    "summary": "2-3 plain sentences: overall state, worst risk, first move.",
    "verdicts": {"F-1a2b3c4d": {"verdict": "confirmed", "note": "…", "fix": "…"}},
    "manual_findings": [{"rule": "DL-14", "kind": "verify", "note": "Ask compliance if the app is on CIMS."}]}
   ```
6. **Render the report**:
   ```bash
   python3 <skill-dir>/scripts/render_report.py guardrails-findings.json --review guardrails-review.json --out compliance-report
   ```
   This writes `compliance-report.html` (self-contained, printable) and `compliance-report.md`. Sections: top fixes required, what's good, what's bad (by area), verify with a human, dates ahead, sources.
7. **Deliver** — give the HTML file (publish it as an artifact if your environment supports that). In chat, say only: score band, number of blockers, the top three fixes. Offer to fix the blockers.

If Python is not available, do steps 3–5 by reading the code against the reference files and write the same sections as Markdown.

## Severity and status

| Severity | Use for |
|---|---|
| BLOCKER | Clear breach of a binding rule, or an agent that can move money or change credit terms with no human approval |
| HIGH | Likely breach, or a missing control a binding rule requires |
| MEDIUM | Guidance gaps, upcoming rules, process gaps |
| LOW / INFO | Hygiene, watch items |

Status is separate from severity: **Binding**, **RBI guidance** (MRM 2026), **Voluntary** (RAAI 2026), **Upcoming** (DPDP from 13 May 2027), **Watch** (NPCI agent protocol). Always show it. Never call guidance mandatory or an upcoming rule "in force".

## Citations

- Cite as: rule id + instrument short name + para, e.g. `DL-04 · NBFC Credit Facilities Dir. 2025 para 14(4)`.
- Use only paragraphs listed in the rule tables of the reference files, or ones you have just read on rbi.org.in. Scanner findings carry the same citations. If unsure, cite the instrument and write "verify para". Never invent a paragraph, threshold or date.
- Each source shows the date it was last verified in `references/sources.md`. For high-stakes reviews with web access, check the "updated as on" date of each cited instrument on rbi.org.in and note any change.
- For NBFC cyber paragraphs, applicability differs by layer (see applicability.md).
- Out of scope for now: payment aggregators, PPIs, card tokenisation, account aggregators, co-lending, KYC procedure detail, SEBI/IRDAI/PFRDA. Say so rather than guess.

## Reference map

| File | Read when |
|---|---|
| `references/applicability.md` | Which rules apply; binding vs guidance; key dates; profile |
| `references/digital-lending.md` | Loan apps, LSPs, KFS, money flows, permissions, limits (DL-*) |
| `references/data-privacy.md` | Data residency, Aadhaar vault, PII in logs, DPDP, CERT-In (DP-*) |
| `references/cyber-security.md` | SDLC, crypto, TLS, access, MFA, VA/PT, payments 2FA, vendors (CY-*) |
| `references/audit-logging.md` | Audit trails, retention, event schema (AU-*) |
| `references/ai-models-agents.md` | Any model, LLM, chatbot or agent (AI-*) — MRM 2026 and RAAI 2026 |
| `references/npci-upi.md` | UPI API limits, agentic payments (NP-*) |
| `references/sources.md` | Instrument names, reference numbers, dates, links |

## Assets and scripts

- `scripts/scan.py` — heuristic scanner. `scripts/render_report.py` — HTML + Markdown report. Both run offline and only read the repo you point them at.
- `scripts/rules.json` — machine catalog the scripts load (57 rules, 40 detectors). Do not read it into context; the reference files hold the same rules in readable form.
- `AGENTS.md` — every rule compiled into one file, for tools without skill support. Do not load it while this SKILL.md is in use.
- `metadata.json` — version, counts and sources.
- `assets/ai-inventory.template.yaml` — AI/model inventory entry (AI-01, AI-02).
- `assets/audit-event.schema.json` — minimum audit event (AU-01, AI-07, DL-01).
- `assets/profile.example.json` — repo profile.
