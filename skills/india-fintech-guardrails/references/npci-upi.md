# NPCI and UPI (NP-01, NP-02)

<!-- BEGIN GENERATED: contents -->
## Contents

- Rules
- Code patterns (NP-01)
- Agentic payments: what is known (Dec 2026)
- Rule details
<!-- END GENERATED CONTENTS -->

For banks acting as UPI PSPs or issuers, and for apps built on top of them.

## Rules

<!-- BEGIN GENERATED: rules table. Edit rules/<ID>.md and run tools/build.py, not this table. -->
| ID | Rule | Source | Status | Severity |
|---|---|---|---|---|
| NP-01 | UPI API discipline: queue and rate-limit system calls | NPCI UPI OC No. 215/2025-26 (whole circular) | Binding | HIGH |
| NP-02 | Agentic UPI payments: no formal NPCI framework yet | NPCI Unified Agent Protocol (reported, not issued); Payment Authentication Dir. 2025 para 6 | Watch | INFO |
<!-- END GENERATED -->

NPCI cited UPI outages in early 2025 caused by heavy status-check traffic. Non-compliance can lead to API restrictions, penalties or a stop on new customer onboarding.

## Code patterns (NP-01)

```js
// Bad: polling balance or status
setInterval(() => upi.send("ReqBalEnq", { vpa }), 30000);

// Good: show balance from the transaction notification; on-demand only, capped per customer
onTxnNotification(n => setBalance(n.availableBalance));
if (await quota.allow(customerId, "balance", 50, "day")) await upi.balanceEnquiry(vpa);
```

- Status checks: back off (for example 90s, then exponential), stop after a cap, use callbacks where available.
- Queue non-customer-initiated calls outside peak hours (NPCI cites 10:00–13:00 and 17:00–21:30 as peak).

## Agentic payments: what is known (Dec 2026)

- NPCI demonstrated agentic UPI payments at Global Fintech Fest 2025 and describes AI-driven payments under UPI Circle as a limited pilot. Reports say the protocol would build on UPI Circle and UPI Reserve Pay.
- At GFF in Sep 2026 NPCI's chairman said it is examining protocols to identify and authorise agents while keeping interoperability, auditability and settlement finality. Reuters reported a planned agent registry and pre-authorised limits. NPCI had not formally published the protocol at the time of writing.
- Private protocols exist (for example Pine Labs' P3P, launched June 2026).

Design for it now: give each agent its own identity, keep user-set limits outside the agent, log intent → authorisation → settlement separately, and make every agent payment revocable by the user. Re-check NPCI circulars before shipping.

<!-- BEGIN GENERATED: rule details. Edit rules/<ID>.md and run tools/build.py. -->
## Rule details

Every rule in full. Open this section only for the rule you are applying.

### NP-01 · UPI API discipline: queue and rate-limit system calls

**HIGH** · Binding · applies to bank · when the product has upi_psp · checked by code

Sources: NPCI UPI OC No. 215/2025-26 (whole circular)

PSPs monitor and moderate UPI API traffic. Balance enquiry is capped at 50 per app per customer per day. AutoPay runs in non-peak hours. System-initiated APIs are queued and rate-limited.

**Fix.** Show balance from transaction notifications, never poll balance or status in loops, and add backoff and caps per customer.

### NP-02 · Agentic UPI payments: no formal NPCI framework yet

**INFO** · Watch · applies to nbfc, bank, lsp, vendor · when the product has ai, payments · checked by design

Sources: NPCI Unified Agent Protocol (reported, not issued); Payment Authentication Dir. 2025 para 6

NPCI is reported to be building a Unified Agent Protocol and agent registry. Until it is formal, agent-initiated payments must still meet RBI two-factor rules or a listed exemption such as an authorised mandate.

**Fix.** Keep the user authenticating each payment or use mandates within their limits. Track NPCI circulars for UAP.

<!-- END GENERATED DETAILS -->
