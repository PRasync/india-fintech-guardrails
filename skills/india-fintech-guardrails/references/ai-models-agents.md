# AI, models and agents (AI-01 … AI-16)

<!-- BEGIN GENERATED: contents -->
## Contents

- Rules
- RAAI oversight modes (para 40)
- Agent design patterns
- AI inventory
- Rule details
<!-- END GENERATED CONTENTS -->

Two RBI documents, one week apart:

| | MRM Guidance 2026 | RAAI Guidance 2026 |
|---|---|---|
| Full name | Guidance on Regulatory Principles for Model Risk Management, 2026 | Guidance on Responsible Adoption of AI in the Financial Sector, 2026 |
| Ref | DoR.ORG.REC.271/26-01-001/2026-27 | RBI/2026-27/327 |
| Issued | 3 Dec 2026 | 10 Dec 2026 |
| Status | RBI guidance; effective 1 Apr 2027 (per RBI press release 2026-2027/1635; the Guidance text states no date). Directions prevail on conflict | Voluntary, principle-based; RBI may regulate later |
| Applies to | Banks of all kinds, NBFCs (all layers), AIFIs, ARCs, CICs | Every entity in the AI value chain for Indian financial services, incl. vendors |
| Background | Replaces Ch. 3 (credit risk models) of the 2002 Guidance Note | Built on the FREE-AI Committee report (13 Aug 2025) |

**What counts as a model (MRM para 7(3))**: any method using assumptions and statistical, economic, financial or analytical techniques, including AI, to produce outputs. **A chatbot is a model** (Illustration 4). Generative and agentic AI are named (para 48). **Purely deterministic rule-based tools are excluded** — a business rule engine is not a model, but a rule engine that calls a scorecard or an LLM is.

## Rules

<!-- BEGIN GENERATED: rules table. Edit rules/<ID>.md and run tools/build.py, not this table. -->
| ID | Rule | Source | Status | Severity |
|---|---|---|---|---|
| AI-01 | Inventory every model and AI system before use | RBI MRM Guidance 2026 paras 20-22; RBI RAAI Guidance 2026 paras 106-109 | Guidance | MEDIUM |
| AI-02 | Risk-tier AI by materiality | RBI MRM Guidance 2026 paras 12, 17-19; RBI RAAI Guidance 2026 paras 35-39 | Guidance | MEDIUM |
| AI-03 | Tell customers they are dealing with AI; offer a human | RBI MRM Guidance 2026 para 55; RBI RAAI Guidance 2026 paras 149, 151 | Guidance | HIGH |
| AI-04 | Explain AI-influenced decisions | RBI MRM Guidance 2026 para 49(1); RBI RAAI Guidance 2026 para 150 | Guidance | HIGH |
| AI-05 | Human override and kill switch, independent of the AI | RBI MRM Guidance 2026 paras 50, 56-59; RBI RAAI Guidance 2026 paras 40-43, 142, 163 | Guidance | HIGH |
| AI-06 | Agents: scoped tools, least privilege, approval for high-impact actions | RBI MRM Guidance 2026 para 54(ii); RBI RAAI Guidance 2026 paras 139-141 | Guidance | BLOCKER |
| AI-07 | Reconstructable logs of AI and agent actions | RBI MRM Guidance 2026 para 52; RBI RAAI Guidance 2026 para 142 | Guidance | HIGH |
| AI-08 | GenAI security: prompt injection, leakage, red-teaming | RBI MRM Guidance 2026 paras 50, 54(i); RBI RAAI Guidance 2026 paras 156-160 | Guidance | HIGH |
| AI-09 | Regulated numbers never come from model text | RBI MRM Guidance 2026 para 49(2) | Guidance | HIGH |
| AI-10 | Fairness checks and consented training data | RBI MRM Guidance 2026 para 49(3); RBI RAAI Guidance 2026 paras 78-80, 154 | Guidance | HIGH |
| AI-11 | Third-party AI: diligence, contracts, fallback | RBI MRM Guidance 2026 paras 43-47; RBI RAAI Guidance 2026 paras 111-129 | Guidance | MEDIUM |
| AI-12 | Pin model versions and log changes | RBI MRM Guidance 2026 paras 37-40; RBI RAAI Guidance 2026 para 129 | Guidance | LOW |
| AI-13 | Independent validation before and after deployment | RBI MRM Guidance 2026 paras 28-32 | Guidance | MEDIUM |
| AI-14 | Monitor, suspend and respond to AI incidents | RBI MRM Guidance 2026 paras 35-36; RBI RAAI Guidance 2026 paras 103, 168-170 | Guidance | MEDIUM |
| AI-15 | Grievance redress covers AI decisions | RBI MRM Guidance 2026 para 24; RBI RAAI Guidance 2026 paras 152-153 | Guidance | MEDIUM |
| AI-16 | Customer data sent to external LLMs: minimise, redact, keep in India | RBI RAAI Guidance 2026 paras 118, 154; NBFC Credit Facilities Dir. 2025 para 14(4); Payment Data Storage circular 2018 (whole circular) | Guidance | HIGH |
<!-- END GENERATED -->

## RAAI oversight modes (para 40)

1. **Human approves each output** — use for credit decisions, collections messages, anything that changes money or terms.
2. **Human monitors and can intervene** — use for servicing chat answering from approved knowledge.
3. **Autonomous within bounds** — use for internal, reversible, low-impact tasks (summaries, routing).

Document the chosen mode and why (para 41). Tier by materiality, not by how clever the model is or by the mere presence of a human (para 38).

## Agent design patterns

**Split read and write tools. Put the approval outside the agent.**

```python
# Bad: the agent can move money
@tool
def disburse_loan(loan_id: str, amount: float):
    return core_banking.disburse(loan_id, amount)

# Good: the agent can only ask; a human (maker-checker) approves in a separate system
@tool
def request_disbursal(loan_id: str) -> str:
    """Create a disbursal request. Needs human approval. Never disburses."""
    req = approvals.create(action="disburse", loan_id=loan_id, requires_approval=True,
                           requested_by=current_agent_identity())
    audit.emit("loan.disburse.requested", loan_id=loan_id, approval_id=req.id)
    return f"Request {req.id} sent for approval."
```

High-impact actions for lending: disburse, transfer, refund, payout, change credit limit, waive charges, write off, approve/sanction, close loan, change KYC, block account. Any of these as an agent tool without an approval gate is a BLOCKER.

**Kill switch independent of the agent (AI-05)**: a server-side flag read on every request, owned by ops, with a tested manual fallback. The agent must not be able to change it. Suspend automatically on drift, error spikes or security events (RAAI para 103).

**Trace every call (AI-07)**: request id, actor, model name + pinned version, prompt template id + hash, retrieved doc ids, tool calls with arguments, output, approver, final decision. Store with audit retention in India. Langfuse/LangSmith/OpenTelemetry are fine as transport; the store must meet AU-02.

**Untrusted input (AI-08)**: keep customer text, emails, PDFs and web pages out of the system prompt. Pass them as user/content blocks. Treat tool outputs as data. Filter outputs for PII before display. Keep an injection test set in CI.

**Regulated numbers (AI-09)**: the model never computes APR, EMI, fees, penal charges, limits or KFS values. A tool fetches them from the loan engine and the model quotes the tool result.

```text
System: Quote amounts, rates and fees only from the `get_loan_terms` tool result. If the tool fails, say you cannot share figures and offer a human.
```

**Disclosure (AI-03)**: first message and chat header say it is an AI assistant, what it cannot do, and how to reach a person. Keep phone/email/branch routes working.

**Fairness (AI-10)**: no gender, religion, caste, community, marital status or disability as features. Test proxies (pincode, name, language) for disparate impact. Log dataset lineage and consent basis.

**External LLMs (AI-16 + AI-11)**:
- Redact PAN/Aadhaar/account/mobile before the call.
- Prefer India-region endpoints (Azure OpenAI in Indian regions, AWS Bedrock in `ap-south-1`, GCP `asia-south1`) or self-hosted models. Confirm the specific model is actually served from that region.
- Contract: no training on your data, retention limits, breach notice, change notice, audit access, exit and data return.
- Pin dated model versions (AI-12) and keep a fallback model or manual path.

## AI inventory

Use `assets/ai-inventory.template.yaml`. One entry per model, prompt-based feature or agent, including third-party and experimental ones (RAAI para 106). Update it in the same PR as the AI change.

<!-- BEGIN GENERATED: rule details. Edit rules/<ID>.md and run tools/build.py. -->
## Rule details

Every rule in full. Open this section only for the rule you are applying.

### AI-01 · Inventory every model and AI system before use

**MEDIUM** · Guidance · applies to nbfc, bank, lsp, vendor · when the product has ai · checked by code

Sources: RBI MRM Guidance 2026 paras 20-22; RBI RAAI Guidance 2026 paras 106-109

No model is used unless it is in the inventory: owner, developer, validator, approver, risk tier, intended use, dependencies, review dates, autonomy level and incidents. Chatbots and third-party models count.

**Fix.** Keep assets/ai-inventory.template.yaml in the repo and update it in the same PR as any AI change.

### AI-02 · Risk-tier AI by materiality

**MEDIUM** · Guidance · applies to nbfc, bank, lsp, vendor · when the product has ai · checked by design

Sources: RBI MRM Guidance 2026 paras 12, 17-19; RBI RAAI Guidance 2026 paras 35-39

Tier models by customers affected, financial impact, autonomy and reversibility. Review tiers yearly. High-risk and GenAI models need approval by the model risk committee.

**Fix.** Add a tier field to each inventory entry and gate deployment on tier-appropriate approval.

### AI-03 · Tell customers they are dealing with AI; offer a human

**HIGH** · Guidance · applies to nbfc, bank, lsp, vendor · when the product has ai · checked by code

Sources: RBI MRM Guidance 2026 para 55; RBI RAAI Guidance 2026 paras 149, 151

Disclose AI use to customers, state its limits, offer human help on request, and keep a non-AI channel.

**Fix.** Show an AI disclosure in the chat header, add 'talk to a person', and keep phone/branch/email paths.

### AI-04 · Explain AI-influenced decisions

**HIGH** · Guidance · applies to nbfc, bank, lsp, vendor · when the product has ai · checked by design

Sources: RBI MRM Guidance 2026 para 49(1); RBI RAAI Guidance 2026 para 150

Explain the main factors behind AI-influenced decisions, with stricter thresholds for material decisions such as credit. Use compensating controls where full explainability is not possible.

**Fix.** Return reason codes with each credit decision and show them to the borrower and to staff.

### AI-05 · Human override and kill switch, independent of the AI

**HIGH** · Guidance · applies to nbfc, bank, lsp, vendor · when the product has ai · checked by code

Sources: RBI MRM Guidance 2026 paras 50, 56-59; RBI RAAI Guidance 2026 paras 40-43, 142, 163

Keep human-in-command oversight with override, suspension and kill-switch mechanisms that work independently of the model or agent, plus a fallback process.

**Fix.** Put every AI feature behind a server-side flag with a manual fallback path. Test the switch in staging every release.

### AI-06 · Agents: scoped tools, least privilege, approval for high-impact actions

**BLOCKER** · Guidance · applies to nbfc, bank, lsp, vendor · when the product has ai · checked by code

Sources: RBI MRM Guidance 2026 para 54(ii); RBI RAAI Guidance 2026 paras 139-141

Define the scope of agent tools, limit actions, apply least privilege, and decide which actions need human approval. Higher consequence means more human control.

**Fix.** Split read and write tools. Put money movement, limit changes, waivers and loan approvals behind a maker-checker approval step outside the agent.

**Incorrect.**

```python
@tool
def waive_penal_charges(loan_id: str, amount: int) -> str:
    """Waive penal charges on a loan."""
    lms.waive_charges(loan_id, amount)   # runs at once, on the model's say-so
    return "Charges waived."
```

**Correct.**

```python
@tool
def request_penal_waiver(loan_id: str, charge_ids: list, reason: str) -> str:
    """Ask for a waiver. This tool does not change the loan."""
    request = approvals.create(kind="penal_waiver", loan_id=loan_id, charge_ids=charge_ids,
                               reason=reason, requested_by="agent:collections-assistant")
    return f"Waiver request {request.id} is waiting for review."

# A maker-checker step outside the agent applies approved waivers.
# The agent holds no write credential for the loan system.
```

### AI-07 · Reconstructable logs of AI and agent actions

**HIGH** · Guidance · applies to nbfc, bank, lsp, vendor · when the product has ai · checked by code

Sources: RBI MRM Guidance 2026 para 52; RBI RAAI Guidance 2026 para 142

Log AI and agent actions so material actions can be reconstructed: inputs, outputs, tool calls, model version, approver.

**Fix.** Trace every LLM call with request id, model+version, prompt hash, tool calls, output and decision; keep with audit retention.

### AI-08 · GenAI security: prompt injection, leakage, red-teaming

**HIGH** · Guidance · applies to nbfc, bank, lsp, vendor · when the product has ai · checked by code

Sources: RBI MRM Guidance 2026 paras 50, 54(i); RBI RAAI Guidance 2026 paras 156-160

Control prompt injection, jailbreaks, poisoning and data leakage. Treat external inputs as untrusted. Do adversarial testing, and structured red-teaming for high-impact systems.

**Fix.** Keep user text out of system prompts, isolate tool outputs, filter outputs for PII, and add an injection test suite to CI.

### AI-09 · Regulated numbers never come from model text

**HIGH** · Guidance · applies to nbfc, bank, lsp, vendor · when the product has ai · checked by code

Sources: RBI MRM Guidance 2026 para 49(2)

Set control boundaries against hallucination using system-level controls.

**Fix.** APR, EMI, fees, penal charges, limits and KFS values come from the loan system of record via tools. The model may only quote them.

### AI-10 · Fairness checks and consented training data

**HIGH** · Guidance · applies to nbfc, bank, lsp, vendor · when the product has ai · checked by code

Sources: RBI MRM Guidance 2026 para 49(3); RBI RAAI Guidance 2026 paras 78-80, 154

Assess bias and apply mitigants. Check data provenance and consent. Use customer data for training or personalisation only within consent and purpose.

**Fix.** Exclude protected attributes and test proxies (pincode, name) for disparate impact. Log dataset lineage and consent basis.

### AI-11 · Third-party AI: diligence, contracts, fallback

**MEDIUM** · Guidance · applies to nbfc, bank, lsp, vendor · when the product has ai · checked by process

Sources: RBI MRM Guidance 2026 paras 43-47; RBI RAAI Guidance 2026 paras 111-129

Do due diligence and your own assessment of AI providers. Contracts cover data use, incidents, change notice, audit access, subcontracting and exit. Plan for concentration risk and fallback. Accountability stays with you.

**Fix.** Keep a vendor file per AI provider; add a fallback model or manual path; validate black-box models by benchmarking and back-testing.

### AI-12 · Pin model versions and log changes

**LOW** · Guidance · applies to nbfc, bank, lsp, vendor · when the product has ai · checked by code

Sources: RBI MRM Guidance 2026 paras 37-40; RBI RAAI Guidance 2026 para 129

Use a structured change process with versioning, change logs and revalidation thresholds. Providers should give notice of model changes.

**Fix.** Pin dated model snapshots, record version in every trace, and revalidate before switching.

### AI-13 · Independent validation before and after deployment

**MEDIUM** · Guidance · applies to nbfc, bank · when the product has ai · checked by process

Sources: RBI MRM Guidance 2026 paras 28-32

Validate models independently before deployment, after changes, on triggers and periodically.

**Fix.** Keep eval suites and validation reports per model version; validators independent of builders.

### AI-14 · Monitor, suspend and respond to AI incidents

**MEDIUM** · Guidance · applies to nbfc, bank, lsp, vendor · when the product has ai · checked by design

Sources: RBI MRM Guidance 2026 paras 35-36; RBI RAAI Guidance 2026 paras 103, 168-170

Monitor performance and stability; define suspension triggers; detect, isolate, investigate and fix AI incidents with root cause analysis.

**Fix.** Dashboards for drift, refusal and error rates; alert thresholds that auto-disable via the AI-05 switch.

### AI-15 · Grievance redress covers AI decisions

**MEDIUM** · Guidance · applies to nbfc, bank, lsp, vendor · when the product has ai · checked by design

Sources: RBI MRM Guidance 2026 para 24; RBI RAAI Guidance 2026 paras 152-153

Grievance redressal covers AI-assisted decisions, and staff can review, correct or override AI outcomes.

**Fix.** Tag complaints that touch AI and give agents an override tool with an audit trail.

### AI-16 · Customer data sent to external LLMs: minimise, redact, keep in India

**HIGH** · Guidance · applies to nbfc, bank, lsp, vendor · when the product has ai · checked by code

Sources: RBI RAAI Guidance 2026 paras 118, 154; NBFC Credit Facilities Dir. 2025 para 14(4); Payment Data Storage circular 2018 (whole circular)

Understand a provider's data handling before sharing data. Lending and payment data must stay in India (DL-04, DP-01).

**Fix.** Redact PII before the call, prefer India-region or self-hosted models, and get no-retention/no-training terms in the contract.

<!-- END GENERATED DETAILS -->
