# Cyber and technology risk (CY-01 … CY-13)

<!-- BEGIN GENERATED: contents -->
## Contents

- Rules
- Code patterns
- Design checklist
- Rule details
<!-- END GENERATED CONTENTS -->

Sources (binding, effective on issue):
- **NBFC Cyber Directions 2026** — RBI/DoS/2026-27/461, 31 Jul 2026. Layered: Ch. III (Base Layer < ₹500 cr, CICs), Ch. IV (Base Layer ≥ ₹500 cr), Ch. V (Middle/Upper/Top). Check the para for your layer.
- **Bank Cyber Directions 2026** — RBI/DoS/2026-27/410, 31 Jul 2026, updated 1 Oct 2026. Commercial banks.
- **Payment Authentication Directions 2025** — RBI/2025-26/79, 25 Sep 2025, compliance by 1 Apr 2026. All payment system providers and participants, banks and non-banks.
- **NBFC Outsourcing Directions 2025** — RBI/DOR/2025-26/363, 28 Nov 2025.

## Rules

<!-- BEGIN GENERATED: rules table. Edit rules/<ID>.md and run tools/build.py, not this table. -->
| ID | Rule | Source | Status | Severity |
|---|---|---|---|---|
| CY-01 | Report cyber incidents to RBI within 6 hours | NBFC Cyber Dir. 2026 paras 28, 141; Bank Cyber Dir. 2026 para 182 | Binding | HIGH |
| CY-02 | Secure SDLC with separate environments | Bank Cyber Dir. 2026 paras 80, 82, 83, 86; NBFC Cyber Dir. 2026 para 39 | Binding | HIGH |
| CY-03 | Strong cryptography only | NBFC Cyber Dir. 2026 para 118; Bank Cyber Dir. 2026 para 140 | Binding | HIGH |
| CY-04 | Mobile and API traffic encrypted end to end | NBFC Cyber Dir. 2026 para 33; Bank Cyber Dir. 2026 para 140 | Binding | HIGH |
| CY-05 | Least-privilege access with logging and review | NBFC Cyber Dir. 2026 paras 21(3), 21(4), 113, 114; Bank Cyber Dir. 2026 paras 112-113 | Binding | HIGH |
| CY-06 | MFA for privileged users of critical systems | NBFC Cyber Dir. 2026 paras 115, 116(2); Bank Cyber Dir. 2026 para 110 | Binding | HIGH |
| CY-07 | VA every 6 months, PT every 12 months | NBFC Cyber Dir. 2026 paras 121, 125; Bank Cyber Dir. 2026 paras 151-152 | Binding | MEDIUM |
| CY-08 | Change and patch management with rollback | NBFC Cyber Dir. 2026 para 112 | Binding | MEDIUM |
| CY-09 | Third-party code free of known vulnerabilities | Bank Cyber Dir. 2026 para 92; NBFC Cyber Dir. 2026 paras 105-106 | Binding | MEDIUM |
| CY-10 | No secrets in source code | Derived control (from CY-03 and DP-03); Bank Cyber Dir. 2026 paras 51, 140 | Binding | HIGH |
| CY-11 | Two-factor authentication for digital payments | Payment Authentication Dir. 2025 paras 6, 8 | Binding | HIGH |
| CY-12 | Backups, DR and drills | NBFC Cyber Dir. 2026 paras 129-137 | Binding | MEDIUM |
| CY-13 | Vendor contracts: audit rights, RBI access, data location | NBFC Outsourcing Dir. 2025 Ch. III-IV; Bank Cyber Dir. 2026 paras 126-135 | Binding | MEDIUM |
<!-- END GENERATED -->

Notes from the texts:
- Bank para 91 says source-code audits for critical apps "may" be considered, and para 162 says red teaming "may" be done. Present both as good practice for banks, not as mandates.
- Bank para 210: notify customers of high-value transactions via alternate channels.
- NBFC para 87: adopt new or emerging technology in line with risk appetite. Use this to link AI work to the board's risk appetite.
- Neither cyber direction names "API security" as its own heading. API controls fall under application security, access control and crypto.

## Code patterns

**Crypto (CY-03)**

| Avoid | Use |
|---|---|
| MD5, SHA-1 for anything security-related | SHA-256/384; HMAC-SHA-256 |
| Plain hash for passwords | argon2id, bcrypt, scrypt |
| DES, 3DES, RC4, AES-ECB | AES-256-GCM, ChaCha20-Poly1305 |
| TLS 1.0/1.1, SSLv3 | TLS 1.2 minimum, prefer 1.3 |

MD5 used only as a non-security checksum is a false positive. Say so in the review note.

**TLS and mobile (CY-04)**: no `usesCleartextTraffic="true"`, no `NSAllowsArbitraryLoads`, no trust-all `X509TrustManager`, no `verify=False`, no `rejectUnauthorized: false`, no `ServerCertificateCustomValidationCallback = (...) => true`. Pin certificates for login, payment and loan APIs.

**Secrets (CY-10)**: keys go to a vault or KMS. If a real key was committed, rotate it; deleting the line is not enough because git history keeps it.

**Payment authentication (CY-11)**: device-bound keys or on-device biometrics plus PIN are fine second factors. Do not send OTP and a "factor" over the same compromised channel. Exemptions are listed in Annexure-1 of the Directions; check before relying on one.

## Design checklist

- [ ] Threat model for each new customer-facing feature and each AI feature.
- [ ] SAST, SCA (dependency scan) and secret scanning in CI; DAST before release.
- [ ] Prod credentials unreachable from dev/test.
- [ ] Admin, cloud console, CI/CD and DB access behind MFA and short-lived roles.
- [ ] Incident runbook with RBI (6h), CERT-In (6h) and DPDP (72h) templates.
- [ ] VA/PT calendar and finding SLAs.

<!-- BEGIN GENERATED: rule details. Edit rules/<ID>.md and run tools/build.py. -->
## Rule details

Every rule in full. Open this section only for the rule you are applying.

### CY-01 · Report cyber incidents to RBI within 6 hours

**HIGH** · Binding · applies to nbfc, bank · checked by process

Sources: NBFC Cyber Dir. 2026 paras 28, 141; Bank Cyber Dir. 2026 para 182

Report cyber incidents to RBI within six hours of detection on the DAKSH platform and notify CERT-In.

**Fix.** Wire alerts to an on-call rota with a 6-hour reporting runbook and DAKSH/CERT-In templates.

### CY-02 · Secure SDLC with separate environments

**HIGH** · Binding · applies to nbfc, bank · checked by code

Sources: Bank Cyber Dir. 2026 paras 80, 82, 83, 86; NBFC Cyber Dir. 2026 para 39

Build with threat modelling, secure coding and security testing before go-live, and keep development, test and production separate.

**Fix.** Add SAST/DAST/SCA to CI, threat-model new features, and block prod credentials in non-prod.

### CY-03 · Strong cryptography only

**HIGH** · Binding · applies to nbfc, bank · checked by code

Sources: NBFC Cyber Dir. 2026 para 118; Bank Cyber Dir. 2026 para 140

Use strong key lengths, algorithms and protocols. No deprecated or insecure standards.

**Fix.** Use AES-GCM, SHA-256+, bcrypt/argon2 for passwords, TLS 1.2+ (prefer 1.3). Remove MD5/SHA-1/DES/RC4/ECB.

### CY-04 · Mobile and API traffic encrypted end to end

**HIGH** · Binding · applies to nbfc, bank · checked by code

Sources: NBFC Cyber Dir. 2026 para 33; Bank Cyber Dir. 2026 para 140

Mobile services protect information assets and use end-to-end encryption. Never disable certificate validation.

**Fix.** Turn off cleartext traffic, remove trust-all certificate code, and add certificate pinning for critical APIs.

### CY-05 · Least-privilege access with logging and review

**HIGH** · Binding · applies to nbfc, bank · checked by design

Sources: NBFC Cyber Dir. 2026 paras 21(3), 21(4), 113, 114; Bank Cyber Dir. 2026 paras 112-113

Role-based, need-to-have access. Log and periodically review elevated access. Limit invalid logons and disable dormant accounts.

**Fix.** Use RBAC/ABAC, just-in-time admin, lockout policies, and quarterly access reviews.

### CY-06 · MFA for privileged users of critical systems

**HIGH** · Binding · applies to nbfc, bank · checked by design

Sources: NBFC Cyber Dir. 2026 paras 115, 116(2); Bank Cyber Dir. 2026 para 110

Use multi-factor authentication for privileged users of critical systems and critical activities.

**Fix.** Enforce MFA on admin consoles, cloud consoles, CI/CD and database access.

### CY-07 · VA every 6 months, PT every 12 months

**MEDIUM** · Binding · applies to nbfc, bank · checked by process

Sources: NBFC Cyber Dir. 2026 paras 121, 125; Bank Cyber Dir. 2026 paras 151-152

Run vulnerability assessment at least every six months and penetration testing at least every 12 months for critical and customer-facing DMZ systems. Fix findings on time.

**Fix.** Schedule VA/PT, track findings to closure with SLAs, and re-test after major releases.

### CY-08 · Change and patch management with rollback

**MEDIUM** · Binding · applies to nbfc, bank · checked by process

Sources: NBFC Cyber Dir. 2026 para 112

Documented change and patch processes with rollback.

**Fix.** Use versioned releases, migration rollbacks and approval gates in CI/CD.

### CY-09 · Third-party code free of known vulnerabilities

**MEDIUM** · Binding · applies to nbfc, bank · checked by code

Sources: Bank Cyber Dir. 2026 para 92; NBFC Cyber Dir. 2026 paras 105-106

Get assurance that vendor and third-party software is free of known vulnerabilities and malware.

**Fix.** Run dependency scanning (SCA) in CI, pin versions, and keep an SBOM.

### CY-10 · No secrets in source code

**HIGH** · Binding · applies to nbfc, bank, lsp, vendor · checked by code

Sources: Derived control (from CY-03 and DP-03); Bank Cyber Dir. 2026 paras 51, 140

Keys and credentials are protected as information assets and never shipped in code.

**Fix.** Move secrets to a vault/KMS, rotate any committed key, and add secret scanning to CI.

### CY-11 · Two-factor authentication for digital payments

**HIGH** · Binding · applies to bank · when the product has payments · checked by code

Sources: Payment Authentication Dir. 2025 paras 6, 8

Every domestic digital payment uses at least two distinct factors, at least one dynamic for non-card-present, and one factor's compromise must not affect the other. Risk-based extra checks are allowed.

**Fix.** Use OTP/device-bound keys/biometric on-device plus PIN. Do not reuse the same channel for both factors.

### CY-12 · Backups, DR and drills

**MEDIUM** · Binding · applies to nbfc, bank · checked by process

Sources: NBFC Cyber Dir. 2026 paras 129-137

Test backup restores, meet defined RTO/RPO, and run DR drills for critical systems.

**Fix.** Automate restore tests, document RTO/RPO per service, and drill switchover.

### CY-13 · Vendor contracts: audit rights, RBI access, data location

**MEDIUM** · Binding · applies to nbfc, bank · checked by process

Sources: NBFC Outsourcing Dir. 2025 Ch. III-IV; Bank Cyber Dir. 2026 paras 126-135

Outsourcing and IT vendor contracts cover audit rights, RBI inspection, data location, incident reporting and exit.

**Fix.** Use a contract checklist for every SaaS/LLM/cloud vendor that touches customer data.

<!-- END GENERATED DETAILS -->
