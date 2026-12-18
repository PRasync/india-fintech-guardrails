# Audit and logging (AU-01 … AU-03, plus links)

<!-- BEGIN GENERATED: contents -->
## Contents

- Rules
- Retention matrix
- Minimum audit event
- Rule details
<!-- END GENERATED CONTENTS -->

Audit evidence is what examiners ask for first. One event model can satisfy several regulators.

## Rules

<!-- BEGIN GENERATED: rules table. Edit rules/<ID>.md and run tools/build.py, not this table. -->
| ID | Rule | Source | Status | Severity |
|---|---|---|---|---|
| AU-01 | Tamper-evident audit trail on sensitive systems | Bank Cyber Dir. 2026 paras 93-97; NBFC Cyber Dir. 2026 paras 109-111 | Binding | HIGH |
| AU-02 | Log retention meets CERT-In now and DPDP from May 2027 | CERT-In Directions 2022 direction (iv); DPDP Rule 6 | Binding | HIGH |
| AU-03 | Clocks synced to NIC/NPL | CERT-In Directions 2022 direction (i) | Binding | MEDIUM |
<!-- END GENERATED -->

Related audit duties elsewhere:
- DL-01: audit trail of borrower consent (lending para 13(1)).
- DL-13: keep the borrower profile used for credit assessment (NBFC para 8(1)).
- AI-07: reconstruct material AI/agent actions (RAAI para 142; MRM para 52).
- AI-12: model change log with versions and approvals (MRM paras 37–40).
- AI-01: model inventory kept for the retention period (MRM paras 20–23).

## Retention matrix

| Data | Minimum | Why |
|---|---|---|
| ICT/system logs | 180 days, in India | CERT-In |
| Logs + related personal data for breach investigation | 1 year (from 13 May 2027) | DPDP Rule 6 |
| Consent receipts | Life of the loan + your legal retention | DL-01, DPDP |
| Credit decision inputs/outputs | Life of the loan + your legal retention | DL-13, MRM |
| AI traces (prompt hash, tool calls, model version, approver) | Same as the decision they support | AI-07 |
| KYC/AML records | As per PML Rules and KYC Directions | NBFC/Bank KYC Dir. 2025 |

Practical default: **365 days hot or warm, in an Indian region**, longer for decision and consent records.

## Minimum audit event

Use `assets/audit-event.schema.json`. Core fields:

```json
{
  "event_id": "01J…",
  "ts": "2026-12-12T10:15:03.120+05:30",
  "actor": {"type": "customer|staff|agent|system", "id": "u_123", "ip": "203.0.113.7"},
  "agent": {"name": "servicing-assistant", "model": "llama3.1:8b@2026-11-02", "run_id": "r_88"},
  "action": "loan.disburse.requested",
  "resource": {"type": "loan", "id": "LN-0042"},
  "purpose": "loan_servicing",
  "consent_id": "c_77",
  "decision": {"outcome": "pending_approval", "reason_codes": ["MAKER_CHECKER"]},
  "approver": null,
  "request_id": "req_9f",
  "prev_hash": "sha256:…",
  "hash": "sha256:…"
}
```

- `prev_hash` + `hash` make the log tamper-evident (hash chain). Anchor the chain head daily in a separate store.
- Write to an append-only sink (object lock / WORM bucket, or an append-only table with no UPDATE/DELETE grants).
- Log identifiers, not raw PII. Keep PAN/Aadhaar out (DP-02, DP-03).
- Store timestamps with offset; sync NTP to NIC/NPL (AU-03).

<!-- BEGIN GENERATED: rule details. Edit rules/<ID>.md and run tools/build.py. -->
## Rule details

Every rule in full. Open this section only for the rule you are applying.

### AU-01 · Tamper-evident audit trail on sensitive systems

**HIGH** · Binding · applies to nbfc, bank · checked by code

Sources: Bank Cyber Dir. 2026 paras 93-97; NBFC Cyber Dir. 2026 paras 109-111

Systems that touch critical or sensitive data keep audit logs with minimum fields (date, timestamp, source, destination), support forensics and non-repudiation, and are monitored.

**Fix.** Emit structured audit events (see assets/audit-event.schema.json) to an append-only, hash-chained store.

### AU-02 · Log retention meets CERT-In now and DPDP from May 2027

**HIGH** · Binding · applies to nbfc, bank, lsp, vendor · checked by code

Sources: CERT-In Directions 2022 direction (iv); DPDP Rule 6

Keep ICT logs at least 180 days in India (CERT-In). From 13 May 2027 keep logs and related personal data at least one year (DPDP Rule 6).

**Fix.** Set retention to 365+ days now to cover both.

### AU-03 · Clocks synced to NIC/NPL

**MEDIUM** · Binding · applies to nbfc, bank, lsp, vendor · checked by process

Sources: CERT-In Directions 2022 direction (i)

Synchronise system clocks with NIC or NPL NTP servers so logs line up for investigations.

**Fix.** Point NTP at time.nplindia.org / samay1.nic.in (or servers traceable to them).

<!-- END GENERATED DETAILS -->
