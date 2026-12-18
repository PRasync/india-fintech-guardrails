# Digital lending (DL-01 … DL-15)

<!-- BEGIN GENERATED: contents -->
## Contents

- Rules
- Design checklist (use in Design mode)
- Code patterns
- Edge cases
- Rule details
<!-- END GENERATED CONTENTS -->

Sources: Chapter III of the **NBFC Credit Facilities Directions 2025** (RBI/DOR/2025-26/347, updated 15 Jul 2026) and the **Bank Credit Facilities Directions 2025** (RBI/DOR/2025-26/154, updated 1 Oct 2026). Both consolidate the Digital Lending Directions of 8 May 2025. Paragraph numbers below match in both, except where noted. All are **binding**.

"Digital lending" covers any remote, automated lending: acquisition, credit assessment, approval, disbursal, recovery and service. A DLA is any app or web platform, standalone or a feature inside a bigger app.

## Rules

<!-- BEGIN GENERATED: rules table. Edit rules/<ID>.md and run tools/build.py, not this table. -->
| ID | Rule | Source | Status | Severity |
|---|---|---|---|---|
| DL-01 | Need-based data with explicit consent and audit trail | NBFC Credit Facilities Dir. 2025 para 13(1); Bank Credit Facilities Dir. 2025 para 13(1) | Binding | HIGH |
| DL-02 | No access to files, media, contacts, call logs or telephony | NBFC Credit Facilities Dir. 2025 para 13(1); Bank Credit Facilities Dir. 2025 para 13(1) | Binding | BLOCKER |
| DL-03 | Borrower consent controls: deny, restrict, retain, revoke, delete | NBFC Credit Facilities Dir. 2025 paras 13(2), 13(3); Bank Credit Facilities Dir. 2025 paras 13(2), 13(3) | Binding | HIGH |
| DL-04 | Lending data stays on servers in India | NBFC Credit Facilities Dir. 2025 para 14(4); Bank Credit Facilities Dir. 2025 para 14(4) | Binding | BLOCKER |
| DL-05 | No biometric data storage unless a statute allows it | NBFC Credit Facilities Dir. 2025 para 14(3); Bank Credit Facilities Dir. 2025 para 14(3) | Binding | BLOCKER |
| DL-06 | Public privacy policy naming third parties | NBFC Credit Facilities Dir. 2025 para 15; Bank Credit Facilities Dir. 2025 para 15 | Binding | MEDIUM |
| DL-07 | Key Fact Statement before signing; signed docs to verified email/SMS | NBFC Credit Facilities Dir. 2025 paras 9(1), 9(3); Bank Credit Facilities Dir. 2025 paras 9(1), 9(3) | Binding | HIGH |
| DL-08 | Direct disbursal and repayment; no pass-through or pool accounts | NBFC Credit Facilities Dir. 2025 paras 10(1)-(3); Bank Credit Facilities Dir. 2025 paras 10(1), 10(2) | Binding | BLOCKER |
| DL-09 | Cooling-off period exit without penalty | NBFC Credit Facilities Dir. 2025 para 11; Bank Credit Facilities Dir. 2025 para 11 | Binding | HIGH |
| DL-10 | Grievance officer shown; 30-day escalation path | NBFC Credit Facilities Dir. 2025 para 12; Bank Credit Facilities Dir. 2025 para 12 | Binding | MEDIUM |
| DL-11 | No automatic credit limit increase | NBFC Credit Facilities Dir. 2025 para 8(2); Bank Credit Facilities Dir. 2025 para 8(2) | Binding | BLOCKER |
| DL-12 | Multi-lender LSP: show all matching offers, no dark patterns | NBFC Credit Facilities Dir. 2025 para 7; Bank Credit Facilities Dir. 2025 para 7 | Binding | HIGH |
| DL-13 | Record the borrower profile used for credit assessment | NBFC Credit Facilities Dir. 2025 para 8(1) | Binding | MEDIUM |
| DL-14 | Report every DLA on CIMS | NBFC Credit Facilities Dir. 2025 para 18; Bank Credit Facilities Dir. 2025 para 18(1) | Binding | MEDIUM |
| DL-15 | Enhanced due diligence on LSPs | NBFC Credit Facilities Dir. 2025 paras 6(2)-(3); Bank Credit Facilities Dir. 2025 para 6(2) | Binding | MEDIUM |
<!-- END GENERATED -->

Para 16 adds: the RE and its LSPs follow RBI technology and cybersecurity standards (the CY-* rules).

## Design checklist (use in Design mode)

- [ ] Onboarding asks only for what underwriting uses. Each field maps to a purpose.
- [ ] Consent screen per purpose, with a link to the privacy policy and a consent receipt stored server-side.
- [ ] Android/iOS permission list reviewed: no contacts, call log, SMS, files/media. Camera/location only inside the KYC step.
- [ ] All stores (DB, object storage, cache, queues, logs, backups, analytics, LLM calls) in Indian regions.
- [ ] KFS rendered from the loan system of record before e-sign; signed PDF sent to verified email/SMS.
- [ ] Money flows: lender → borrower account; borrower → lender account. No LSP wallet in between.
- [ ] Cooling-off state in the loan lifecycle with correct payoff.
- [ ] Grievance screen with officer details and CMS link.
- [ ] Credit limit changes only through a borrower request flow.
- [ ] Multi-lender marketplaces show a neutral comparison table.
- [ ] Release checklist includes "update CIMS DLA entry".

## Code patterns

**Android permissions (DL-02)**

```xml
<!-- Bad: any of these in a lending app -->
<uses-permission android:name="android.permission.READ_CONTACTS"/>
<uses-permission android:name="android.permission.READ_CALL_LOG"/>
<uses-permission android:name="android.permission.READ_EXTERNAL_STORAGE"/>

<!-- OK: camera only, requested at the KYC step -->
<uses-permission android:name="android.permission.CAMERA"/>
```

For OTP autofill, use the SMS Retriever or SMS User Consent API instead of `READ_SMS`. SMS access is likely a "telephony function" under para 13(1) and Google Play's Financial Services policy also restricts it for Indian personal-loan apps.

Flutter/React Native: watch for `contacts_service`, `flutter_contacts`, `call_log`, `telephony`, `react-native-contacts`, `expo-contacts`, `react-native-call-log`, `expo-media-library`.

**Regions (DL-04)**: India regions are AWS `ap-south-1`/`ap-south-2`, Azure `centralindia`/`southindia`/`westindia`, GCP `asia-south1`/`asia-south2`, OCI `ap-mumbai-1`/`ap-hyderabad-1`. A foreign region is fine only if it never holds or processes borrower data (for example a CloudFront certificate in `us-east-1`). Say why in the review note.

**Repayment flow (DL-08)**

```python
# Bad: LSP collects first, sweeps later
transfer(to="lsp_pool_account", amount=emi)

# Good: mandate debits straight to the lender's collection account
mandate.debit(account=lender.collection_account, amount=emi, ref=loan_id)
```

**Credit limit (DL-11)**

```python
# Bad
if borrower.on_time_payments > 6:
    borrower.credit_limit *= 1.5

# Good
def increase_credit_limit(borrower, request: LimitRequest):
    assert request.initiated_by == "borrower" and request.explicit_consent
    decision = assess(borrower, request)
    store(request, decision)          # evaluated and recorded
```

**KFS (DL-07, also AI-09)**: render APR, fees and penal charges from the loan engine. Never let a template, a frontend calculation or an LLM compute them separately.

## Edge cases

- **Co-lending / multiple REs**: each RE is responsible for its LSP. The LSP's app must satisfy every RE.
- **BNPL inside a merchant app**: still a DLA if it offers credit. The merchant app's other permissions matter if the lending feature runs in the same app.
- **Biometric KYC**: a pass/fail face-match result from a permitted provider is not "storing biometrics". Persisting embeddings or templates is.
- **Analytics and crash SDKs** collect device data. Treat them as data collection under 13(1) and as foreign processing under 14(4) if they send data abroad.

<!-- BEGIN GENERATED: rule details. Edit rules/<ID>.md and run tools/build.py. -->
## Rule details

Every rule in full. Open this section only for the rule you are applying.

### DL-01 · Need-based data with explicit consent and audit trail

**HIGH** · Binding · applies to nbfc, bank, lsp · when the product has digital_lending · checked by code

Sources: NBFC Credit Facilities Dir. 2025 para 13(1); Bank Credit Facilities Dir. 2025 para 13(1)

Digital lending apps collect only data needed for the loan, with the borrower's prior, explicit consent, and keep an audit trail of that consent.

**Fix.** Record a consent event (purpose, data items, timestamp, channel, version of notice) before each collection. Drop fields the credit decision does not use.

### DL-02 · No access to files, media, contacts, call logs or telephony

**BLOCKER** · Binding · applies to nbfc, bank, lsp · when the product has digital_lending · checked by code

Sources: NBFC Credit Facilities Dir. 2025 para 13(1); Bank Credit Facilities Dir. 2025 para 13(1)

Digital lending apps must not access mobile files and media, contact list, call logs or telephony functions. One-time camera, microphone or location access is allowed for onboarding/KYC with explicit consent.

**Why.** The 2022 digital lending crackdown was driven by apps that harvested contacts to harass borrowers.

**Fix.** Remove the permission and the SDK that needs it. Use one-time camera/location during KYC only, with consent, and release access after.

**Incorrect.**

```xml
<!-- AndroidManifest.xml: a "refer a friend" screen that reads the address book -->
<uses-permission android:name="android.permission.READ_CONTACTS" />
<uses-permission android:name="android.permission.READ_CALL_LOG" />
<uses-permission android:name="android.permission.READ_EXTERNAL_STORAGE" />
```

```kotlin
val cursor = contentResolver.query(
    ContactsContract.CommonDataKinds.Phone.CONTENT_URI, null, null, null, null)
// ...every number is uploaded to the referral backend
```

**Correct.**

```xml
<!-- No contacts, call log, SMS or storage permission. Camera is requested at the KYC step only. -->
<uses-permission android:name="android.permission.INTERNET" />
<uses-permission android:name="android.permission.CAMERA" />
```

```kotlin
// The borrower picks the friend inside WhatsApp or Messages. The app never sees the contact list.
val send = Intent(Intent.ACTION_SEND).apply {
    type = "text/plain"
    putExtra(Intent.EXTRA_TEXT, "Join me on QuickLoan: https://quickloan.example/r/$referralCode")
}
startActivity(Intent.createChooser(send, "Invite a friend"))
```

### DL-03 · Borrower consent controls: deny, restrict, retain, revoke, delete

**HIGH** · Binding · applies to nbfc, bank, lsp · when the product has digital_lending · checked by code

Sources: NBFC Credit Facilities Dir. 2025 paras 13(2), 13(3); Bank Credit Facilities Dir. 2025 paras 13(2), 13(3)

Borrowers can give or deny consent for specific data, restrict sharing with third parties, choose retention, revoke consent, and ask for deletion. The purpose of each consent is disclosed.

**Fix.** Build a consent centre: per-purpose toggles, third-party sharing switch, revoke button, deletion request flow, and a purpose label on every consent prompt.

### DL-04 · Lending data stays on servers in India

**BLOCKER** · Binding · applies to nbfc, bank, lsp · when the product has digital_lending · checked by code

Sources: NBFC Credit Facilities Dir. 2025 para 14(4); Bank Credit Facilities Dir. 2025 para 14(4)

Data collected by the RE/LSP/DLA is stored only on servers located in India. If processed abroad, delete it there and bring it back to India within 24 hours.

**Fix.** Pin databases, object storage, backups, logs and queues to Indian regions. Route any foreign processing through a delete-and-repatriate job with evidence.

**Incorrect.**

```hcl
variable "region" {
  default = "us-east-1"
}

provider "aws" {
  region = var.region
}

resource "aws_s3_bucket" "kyc_documents" {
  bucket = "quickloan-kyc-documents"   # PAN scans, selfies, bank statements
}
```

**Correct.**

```hcl
variable "region" {
  default = "ap-south-1" # Mumbai. ap-south-2 is Hyderabad.
  validation {
    condition     = contains(["ap-south-1", "ap-south-2"], var.region)
    error_message = "Borrower data must stay on servers in India (RBI digital lending, para 14(4))."
  }
}

provider "aws" {
  region = var.region
}

resource "aws_s3_bucket" "kyc_documents" {
  bucket = "quickloan-kyc-documents"
}
```

Apply the same pin to backups, replicas, log sinks and queues: data leaves India through those as often as through the main store.

### DL-05 · No biometric data storage unless a statute allows it

**BLOCKER** · Binding · applies to nbfc, bank, lsp · when the product has digital_lending · checked by code

Sources: NBFC Credit Facilities Dir. 2025 para 14(3); Bank Credit Facilities Dir. 2025 para 14(3)

Do not store or collect borrower biometric data unless allowed under statutory guidelines.

**Fix.** Do not persist face embeddings, fingerprints or templates. Use liveness/face-match as a pass/fail result from a permitted provider and store only the result.

**Incorrect.**

```python
faces = face_model.get(selfie_image)
embedding = faces[0].embedding                      # a 512-dimension face template
db.execute(
    "INSERT INTO borrower_faces (borrower_id, embedding) VALUES (%s, %s)",
    (borrower_id, embedding.tolist()),
)
```

**Correct.**

```python
# A permitted KYC provider runs the match and returns a decision, not a template.
result = kyc_provider.face_match(selfie_image, id_photo_ref)
db.execute(
    "INSERT INTO kyc_checks (borrower_id, check_type, passed, provider_ref, checked_at) "
    "VALUES (%s, 'face_match', %s, %s, now())",
    (borrower_id, result.passed, result.reference_id),
)
# No face embedding, template or fingerprint is written anywhere by this service.
```

### DL-06 · Public privacy policy naming third parties

**MEDIUM** · Binding · applies to nbfc, bank, lsp · when the product has digital_lending · checked by design

Sources: NBFC Credit Facilities Dir. 2025 para 15; Bank Credit Facilities Dir. 2025 para 15

A comprehensive privacy policy is public on the RE and LSP websites and names third parties allowed to collect personal data.

**Fix.** Publish the policy, link it in-app at consent time, and keep the third-party list in sync with your SDK inventory.

### DL-07 · Key Fact Statement before signing; signed docs to verified email/SMS

**HIGH** · Binding · applies to nbfc, bank, lsp · when the product has digital_lending · checked by code

Sources: NBFC Credit Facilities Dir. 2025 paras 9(1), 9(3); Bank Credit Facilities Dir. 2025 paras 9(1), 9(3)

Show the Key Fact Statement (KFS) before the loan contract. Send digitally signed loan documents, including the KFS, to the borrower's verified email or SMS.

**Fix.** Add a KFS step that renders APR, fees and penal charges from the loan system of record. Block e-sign until the KFS is viewed. Send signed PDFs to verified contacts.

### DL-08 · Direct disbursal and repayment; no pass-through or pool accounts

**BLOCKER** · Binding · applies to nbfc, bank, lsp · when the product has digital_lending · checked by code

Sources: NBFC Credit Facilities Dir. 2025 paras 10(1)-(3); Bank Credit Facilities Dir. 2025 paras 10(1), 10(2)

Disburse to the borrower's bank account (listed exceptions apply). Repayments go straight to the RE's account. No LSP pass-through or pool accounts, and no third-party control of fund flows.

**Fix.** Use RE-owned collection accounts and mandates. Remove any flow where an LSP, nodal or escrow account holds borrower money in between.

**Incorrect.**

```python
# The LSP collects EMIs into its own pool account and settles with the lender weekly.
def collect_emi(loan, amount):
    return gateway.create_payment_link(amount, beneficiary=LSP_POOL_ACCOUNT)

def disburse(loan):
    return gateway.transfer(source=LSP_POOL_ACCOUNT,
                            destination=loan.borrower_account, amount=loan.amount)
```

**Correct.**

```python
# Money moves between the lender (RE) and the borrower only.
def collect_emi(loan, amount):
    return gateway.create_payment_link(amount, beneficiary=RE_COLLECTION_ACCOUNT,
                                       reference=loan.id)

def disburse(loan):
    return gateway.transfer(source=RE_DISBURSAL_ACCOUNT,
                            destination=loan.borrower_verified_account,
                            amount=loan.sanctioned_amount, reference=loan.id)
```

### DL-09 · Cooling-off period exit without penalty

**HIGH** · Binding · applies to nbfc, bank, lsp · when the product has digital_lending · checked by code

Sources: NBFC Credit Facilities Dir. 2025 para 11; Bank Credit Facilities Dir. 2025 para 11

Borrowers can exit during a cooling-off period (at least one day) by paying principal and proportionate APR, without penalty. A disclosed one-time processing fee may be kept.

**Fix.** Implement a cooling-off state in the loan lifecycle with a self-serve exit and correct payoff maths. Show the window in the KFS.

### DL-10 · Grievance officer shown; 30-day escalation path

**MEDIUM** · Binding · applies to nbfc, bank, lsp · when the product has digital_lending · checked by code

Sources: NBFC Credit Facilities Dir. 2025 para 12; Bank Credit Facilities Dir. 2025 para 12

Display the grievance redressal / nodal officer details on the app and website. Unresolved complaints after 30 days can go to the RBI Complaint Management System.

**Fix.** Add a grievance screen with officer name and contacts, ticket tracking, and the RBI CMS link after 30 days.

### DL-11 · No automatic credit limit increase

**BLOCKER** · Binding · applies to nbfc, bank, lsp · when the product has digital_lending · checked by code

Sources: NBFC Credit Facilities Dir. 2025 para 8(2); Bank Credit Facilities Dir. 2025 para 8(2)

Credit limits are not increased automatically. An increase needs an explicit borrower request that is evaluated and recorded.

**Fix.** Replace auto-bump jobs with an offer flow: borrower requests, you assess, you store the request and decision.

**Incorrect.**

```python
@scheduler.cron("0 2 * * *")
def bump_limits():
    for account in accounts.with_clean_repayment(months=6):
        account.credit_limit = round(account.credit_limit * 1.25)   # silent increase
        account.save()
```

**Correct.**

```python
@scheduler.cron("0 2 * * *")
def offer_limit_increases():
    for account in accounts.with_clean_repayment(months=6):
        offers.create(account.id, proposed_limit=round(account.credit_limit * 1.25))
        # The limit is unchanged until the borrower asks for it.

def handle_limit_request(account_id, offer_id, consent):
    request = limit_requests.record(account_id, offer_id, consent)   # who asked, when, for what
    decision = underwriting.assess(request)                          # evaluated, not automatic
    limit_requests.record_decision(request.id, decision)
    if decision.approved:
        accounts.set_limit(account_id, decision.new_limit, reason=f"request {request.id}")
```

### DL-12 · Multi-lender LSP: show all matching offers, no dark patterns

**HIGH** · Binding · applies to lsp, nbfc, bank · when the product has digital_lending · checked by design

Sources: NBFC Credit Facilities Dir. 2025 para 7; Bank Credit Facilities Dir. 2025 para 7

An LSP working with several lenders shows all matching offers, names unmatched lenders, and shows lender, amount, tenor, APR, monthly obligation, penal charges and a KFS link. Content is unbiased with no dark patterns.

**Fix.** Render a neutral comparison table. No pre-selected lender, no commission-based ranking, no fake urgency.

### DL-13 · Record the borrower profile used for credit assessment

**MEDIUM** · Binding · applies to nbfc, bank, lsp · when the product has digital_lending · checked by code

Sources: NBFC Credit Facilities Dir. 2025 para 8(1)

Capture the borrower's economic profile used to assess creditworthiness and keep it for audit.

**Fix.** Persist the inputs, model version and decision for each credit assessment in an append-only store.

### DL-14 · Report every DLA on CIMS

**MEDIUM** · Binding · applies to nbfc, bank · when the product has digital_lending · checked by process

Sources: NBFC Credit Facilities Dir. 2025 para 18; Bank Credit Facilities Dir. 2025 para 18(1)

Every digital lending app is reported to RBI on CIMS in the prescribed format and kept updated. The Chief Compliance Officer certifies the data.

**Fix.** Add 'CIMS DLA update' to your release checklist when you launch, rename or retire an app.

### DL-15 · Enhanced due diligence on LSPs

**MEDIUM** · Binding · applies to nbfc, bank · when the product has digital_lending · checked by process

Sources: NBFC Credit Facilities Dir. 2025 paras 6(2)-(3); Bank Credit Facilities Dir. 2025 para 6(2)

Do enhanced due diligence before signing an LSP (tech capability, data privacy, storage, conduct) and review periodically.

**Fix.** Keep an LSP register with due-diligence evidence and review dates.

<!-- END GENERATED DETAILS -->
