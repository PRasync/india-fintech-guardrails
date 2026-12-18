# Data and privacy (DP-01 … DP-08)

<!-- BEGIN GENERATED: contents -->
## Contents

- Rules
- DPDP timeline
- Aadhaar (DP-02) in practice
- Logs, URLs, analytics (DP-03)
- Incident clocks
- Rule details
<!-- END GENERATED CONTENTS -->

## Rules

<!-- BEGIN GENERATED: rules table. Edit rules/<ID>.md and run tools/build.py, not this table. -->
| ID | Rule | Source | Status | Severity |
|---|---|---|---|---|
| DP-01 | Payment system data stored only in India | Payment Data Storage circular 2018 (with its FAQs) | Binding | BLOCKER |
| DP-02 | Aadhaar numbers only in an Aadhaar Data Vault | UIDAI Circular of 25 Jul 2017; Circular 14 of 2025; ADV FAQs | Binding | BLOCKER |
| DP-03 | No personal data or secrets in logs, URLs or analytics | Bank Cyber Dir. 2026 paras 51-53; DPDP Rule 6 | Binding | HIGH |
| DP-04 | DPDP notice and consent | DPDP Act ss. 5-6; Rule 3 | Upcoming from 2027-05-13 | MEDIUM |
| DP-05 | DPDP security safeguards and one-year log retention | DPDP Rule 6 | Upcoming from 2027-05-13 | MEDIUM |
| DP-06 | DPDP breach notice: without delay, detailed report in 72 hours | DPDP Rule 7 | Upcoming from 2027-05-13 | MEDIUM |
| DP-07 | Erase personal data when the purpose ends | DPDP Act s.8(7) | Upcoming from 2027-05-13 | MEDIUM |
| DP-08 | CERT-In: 6-hour reporting and 180-day logs in India | CERT-In Directions 2022 directions (ii), (iv) | Binding | HIGH |
<!-- END GENERATED -->

Lending data residency is DL-04 (stricter: 24 hours, all DLA data). Payment data residency is DP-01. A lending app that also handles repayments via UPI or cards meets both.

## DPDP timeline

| From | What applies |
|---|---|
| 13 Nov 2025 | Rules 1, 2, 17–21 (definitions, Data Protection Board set-up) |
| 13 Nov 2026 | Rule 4: Consent Managers can register |
| 13 May 2027 | Rules 3, 5–16, 22, 23: notices, safeguards, breach reporting, retention, children's data, rights |

Until 13 May 2027 the IT Act SPDI Rules 2011 still apply. Build for DPDP now: retrofitting consent and erasure later is expensive.

## Aadhaar (DP-02) in practice

- Only the Aadhaar Data Vault (ADV) holds the number and eKYC data (including the eKYC XML/PDF), encrypted, keys in an HSM not shared with other entities.
- Every other table stores a **reference key** that cannot be reversed to the number. UIDAI Circular 14 of 2025 says hashing the Aadhaar number is not allowed as the reference key.
- Do not keep masked (`XXXX-XXXX-1234`) or encrypted copies elsewhere. Only the last 4 digits may live outside the vault.
- Data in the ADV should come from UIDAI after authentication, not from raw user input.
- Applies to entities that collect or store Aadhaar numbers (AUA/KUA/sub-AUA and similar). Check UIDAI's applicability clarifications for your case.

```python
# Bad
aadhaar_key = sha256(aadhaar.encode()).hexdigest()
db.borrowers.insert(aadhaar_number=aadhaar)

# Good
ref = adv_client.store(aadhaar_from_uidai_response)   # vault returns random ref key
db.borrowers.insert(aadhaar_ref=ref, aadhaar_last4=aadhaar[-4:])
```

## Logs, URLs, analytics (DP-03)

Mask at the logger, not at every call site.

```python
class PiiFilter(logging.Filter):
    PAT = re.compile(r"\b([A-Z]{5}\d{4}[A-Z]|\d{12}|\d{9,18})\b")   # PAN, Aadhaar-like, account-like
    def filter(self, rec):
        rec.msg = self.PAT.sub(lambda m: "****" + m.group(0)[-4:], str(rec.msg))
        return True
```

- Never put PAN, Aadhaar, account number, mobile, OTP or DOB in query strings. Use POST bodies or opaque IDs.
- Error trackers and product analytics (Sentry, Mixpanel, Firebase, Clevertap and similar): scrub PII before send, and check where the vendor stores data (DL-04, DP-01).
- OTP, MPIN, UPI PIN, CVV: never logged, never stored in plain form.

## Incident clocks

Several clocks can run on one breach:

| Clock | To | Trigger |
|---|---|---|
| 6 hours | RBI (DAKSH) | Cyber incident at an RE (CY-01) |
| 6 hours | CERT-In | Specified cyber incidents (DP-08) |
| Without delay + 72 hours | Data Protection Board and affected people | Personal data breach, from 13 May 2027 (DP-06) |

Pre-write all three templates in the incident runbook.

<!-- BEGIN GENERATED: rule details. Edit rules/<ID>.md and run tools/build.py. -->
## Rule details

Every rule in full. Open this section only for the rule you are applying.

### DP-01 · Payment system data stored only in India

**BLOCKER** · Binding · applies to bank, nbfc, lsp, vendor · when the product has payments · checked by code

Sources: Payment Data Storage circular 2018 (with its FAQs)

Entire payment system data is stored in systems located only in India. If processed abroad, delete it there and bring it back within one business day or 24 hours, whichever is earlier.

**Fix.** Keep transaction and payment data stores in Indian regions. Audit SDKs and SaaS that see payment data.

**Incorrect.**

```yaml
# payments-service.yaml
events:
  bootstrap: "pkc-x1y2z.us-west-2.aws.confluent.cloud:9092"   # UPI and card transaction events
analytics:
  sink: "https://events.eu.example-analytics.com/v1/track"   # full transaction payloads
```

**Correct.**

```yaml
# payments-service.yaml
events:
  bootstrap: "pkc-a1b2c.ap-south-1.aws.confluent.cloud:9092"   # cluster in Mumbai
analytics:
  sink: "https://analytics.internal.example.in/v1/track"        # hosted in India
  fields: [txn_id, status, amount_band, created_at]             # no account, VPA or card data
```

### DP-02 · Aadhaar numbers only in an Aadhaar Data Vault

**BLOCKER** · Binding · applies to nbfc, bank, lsp, vendor · when the product has aadhaar · checked by code

Sources: UIDAI Circular of 25 Jul 2017; Circular 14 of 2025; ADV FAQs

Store Aadhaar numbers and connected data only in an encrypted Aadhaar Data Vault (HSM-backed). Other systems use a reference key. Hashing Aadhaar is not allowed as a reference key. No masked or encrypted copies elsewhere (last 4 digits only).

**Fix.** Introduce an ADV service. Replace aadhaar columns with reference keys. Remove hashes and masked copies from business databases and logs.

**Incorrect.**

```python
class Borrower(Base):
    __tablename__ = "borrowers"
    aadhaar_number = Column(String(12))   # the full number in the business database
    aadhaar_hash = Column(String(64))     # sha256 of the number, used as a lookup key
```

**Correct.**

```python
class Borrower(Base):
    __tablename__ = "borrowers"
    aadhaar_ref = Column(String(36))      # reference key issued by the Aadhaar Data Vault
    aadhaar_last4 = Column(String(4))     # for display only

def link_aadhaar(borrower, aadhaar_number):
    # The vault encrypts the number with HSM-held keys and returns a random reference.
    borrower.aadhaar_ref = adv_client.store(aadhaar_number)
    borrower.aadhaar_last4 = aadhaar_number[-4:]
    # The full number is never written to this database, its logs or analytics.
```

### DP-03 · No personal data or secrets in logs, URLs or analytics

**HIGH** · Binding · applies to nbfc, bank, lsp, vendor · checked by code

Sources: Bank Cyber Dir. 2026 paras 51-53; DPDP Rule 6

Protect customer personal and sensitive data across its lifecycle, including logs, analytics, crash reports and third parties.

**Fix.** Mask PAN, Aadhaar, account, card, mobile and OTP at the logger. Move identifiers out of query strings. Strip PII from analytics and error trackers.

### DP-04 · DPDP notice and consent

**MEDIUM** · Upcoming from 2027-05-13 · applies to nbfc, bank, lsp, vendor · checked by code

Sources: DPDP Act ss. 5-6; Rule 3

Give a clear, itemised notice in plain language before consent. Consent must be free, specific, informed and as easy to withdraw as to give.

**Fix.** Version your notices, store consent receipts, and add a one-tap withdrawal path.

### DP-05 · DPDP security safeguards and one-year log retention

**MEDIUM** · Upcoming from 2027-05-13 · applies to nbfc, bank, lsp, vendor · checked by code

Sources: DPDP Rule 6

Use reasonable safeguards: encryption/masking/tokenisation, access control, monitoring, backups, and keep logs and related personal data for at least one year.

**Fix.** Encrypt at rest and in transit, enforce RBAC, centralise access logs, and set retention to 365 days or more.

### DP-06 · DPDP breach notice: without delay, detailed report in 72 hours

**MEDIUM** · Upcoming from 2027-05-13 · applies to nbfc, bank, lsp, vendor · checked by process

Sources: DPDP Rule 7

Tell affected people and the Data Protection Board without delay, then send a detailed report to the Board within 72 hours.

**Fix.** Add breach playbooks with templated notices and a 72-hour clock alongside the 6-hour RBI/CERT-In clock.

### DP-07 · Erase personal data when the purpose ends

**MEDIUM** · Upcoming from 2027-05-13 · applies to nbfc, bank, lsp, vendor · checked by code

Sources: DPDP Act s.8(7)

Erase personal data once the purpose is served or consent is withdrawn, unless another law requires you to keep it (for example KYC/AML record keeping).

**Fix.** Tag data with purpose and legal-hold basis. Run scheduled erasure jobs that skip records under statutory retention.

### DP-08 · CERT-In: 6-hour reporting and 180-day logs in India

**HIGH** · Binding · applies to nbfc, bank, lsp, vendor · checked by code

Sources: CERT-In Directions 2022 directions (ii), (iv)

Report specified cyber incidents to CERT-In within 6 hours, keep logs of all ICT systems for a rolling 180 days within India, and sync clocks to NIC/NPL NTP.

**Fix.** Set log retention to 180 days or more in an Indian region, sync NTP to NIC/NPL, and pre-fill CERT-In reporting templates.

<!-- END GENERATED DETAILS -->
