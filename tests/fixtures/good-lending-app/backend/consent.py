from dataclasses import dataclass
@dataclass
class ConsentRecord:
    consent_id: str
    borrower_id: str
    purpose: str
    data_items: list
    notice_version: str

def revoke_consent(consent_id: str):
    audit_log.append("consent.revoked", consent_id=consent_id)
