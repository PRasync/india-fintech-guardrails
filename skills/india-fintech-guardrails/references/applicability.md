# Applicability: who must follow what

Read this first in any review, and whenever you are unsure which rules apply.

## 1. Pin down the entity

Ask, or infer from the repo (README, package names, legal footers), then store the answer in `.fintech-guardrails.json` at the repo root.

| `entity_type` | Means | Main instruments |
|---|---|---|
| `nbfc` | RBI-registered NBFC (incl. HFC, NBFC-MFI) | NBFC Credit Facilities Dir. 2025 (Ch. III digital lending), NBFC Cyber Dir. 2026, NBFC Outsourcing Dir. 2025, NBFC KYC Dir. 2025, MRM Guidance 2026, RAAI 2026 |
| `bank` | Commercial bank (not SFB, Payments Bank, LAB for the cyber directions) | Bank Credit Facilities Dir. 2025 (Ch. III), Bank Cyber Dir. 2026, Authentication Dir. 2025, Payment Data Storage, NPCI rules if a UPI PSP, MRM 2026, RAAI 2026 |
| `lsp` | Lending Service Provider / fintech partner of a bank or NBFC | Not directly regulated, but the RE must contract every digital lending rule down to you. Treat DL rules as binding on your code. |
| `vendor` | SaaS, cloud, AI or core-banking vendor to REs | Outsourcing rules flow down by contract. RAAI covers the whole AI value chain. |

Small Finance Banks, Payments Banks, co-operative banks, ARCs and CICs have their own consolidated directions. Use the bank rules as a close guide and say so in the report.

## 2. NBFC layers (Scale Based Regulation)

The NBFC Cyber Directions 2026 apply chapter by chapter:

| Layer | Chapter that applies |
|---|---|
| Base Layer, assets below ₹500 crore, and CICs | Chapter III (lighter baseline) |
| Base Layer, assets ₹500 crore and above | Chapter IV |
| Middle, Upper and Top Layer (not CICs) | Chapter V (full framework) |

Paragraph numbers in this skill come from the 31 Jul 2026 text. When you cite a cyber paragraph to a Base Layer NBFC, check the matching paragraph in its own chapter. Say "verify para for your layer" if you have not checked.

## 3. Products switch rules on

| Product flag | Turns on |
|---|---|
| `digital_lending` | DL-01 … DL-15 |
| `payments` | DP-01 (payment data in India), CY-11 (2FA for payments, banks) |
| `upi_psp` | NP-01 (also sets `payments`) |
| `aadhaar` | DP-02 (Aadhaar Data Vault) |
| `ai` (`uses_ai: true`) | AI-01 … AI-16, NP-02 |

The scanner also switches these on from code signals (loan words, LLM SDKs, UPI APIs, "aadhaar"). A profile flag forces a product on; code evidence can still turn one on that the profile missed.

## 4. Status: how hard is each rule?

| Status | Meaning | How to talk about it |
|---|---|---|
| Binding | In force now (Directions, circulars, statute, CERT-In, UIDAI) | "must" |
| RBI guidance | Final RBI supervisory guidance. MRM 2026 takes effect 1 Apr 2027 (confirm in text). Directions prevail on conflict. | "RBI expects"; examiners will check |
| Voluntary | RAAI Guidance 2026. Principles and best practice. RBI says it may regulate later. | "RBI recommends" |
| Upcoming | DPDP Rules 3, 5–16, 22, 23 from 13 May 2027 | "from 13 May 2027 you must" |
| Watch | Reported, not issued (NPCI Unified Agent Protocol) | "expected; design for it" |

Never call guidance mandatory. Never call an upcoming rule "in force". When a rule cites both MRM and RAAI, MRM sets the bar for REs; RAAI adds practices.

## 5. Key dates (as verified 12 Dec 2026)

| Date | What |
|---|---|
| 28 Apr 2022 | CERT-In Directions (6-hour reporting, 180-day logs) |
| 25 Sep 2025 → 1 Apr 2026 | Payment Authentication Directions issued → compliance date |
| 13 Nov 2025 | DPDP Rules notified; Rules 1, 2, 17–21 in force |
| 28 Nov 2025 | RBI consolidated directions by entity type (238 Master Directions) |
| 31 Jul 2026 | NBFC and Bank Cyber Directions 2026 (effective immediately) |
| 13 Nov 2026 | DPDP Rule 4 (Consent Managers) in force |
| 3 Dec 2026 | MRM Guidance 2026 issued |
| 10 Dec 2026 | RAAI Guidance 2026 issued (voluntary) |
| 1 Apr 2027 | MRM Guidance effective (per RBI press release 2026-2027/1635) |
| 13 May 2027 | DPDP core duties in force (notice, safeguards, breach, erasure) |

## 6. Profile file

Copy `assets/profile.example.json`. Keep it in the repo so every session and CI run uses the same answers.

```json
{
  "entity_type": "nbfc",
  "nbfc_layer": "ML",
  "products": ["digital_lending"],
  "uses_ai": true,
  "ai_customer_facing": true,
  "handles_aadhaar": false,
  "regulated_entity_partner": null,
  "notes": "Personal loans via own app; co-lends with a bank."
}
```

If you cannot get an answer, assume `nbfc` + Middle Layer + products from code signals, and print that assumption at the top of the report.
