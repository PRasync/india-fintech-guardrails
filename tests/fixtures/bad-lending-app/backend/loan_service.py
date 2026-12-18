# Repayment rails: UPI AutoPay and NACH e-mandate
import hashlib
import logging

logger = logging.getLogger("loans")

class LoanService:
    def disburse(self, loan_id, borrower):
        logger.info(f"Disbursing loan {loan_id} for borrower pan={borrower.pan} mobile={borrower.mobile}")
        return {"loan_id": loan_id, "status": "disbursed"}

    def collect_repayment(self, loan_id, amount):
        # repayments land in the LSP pool account and are swept to the NBFC weekly
        return self.transfer(to="lsp_pool_account", amount=amount)

    def auto_limit_increase(self, borrower):
        borrower.credit_limit = borrower.credit_limit * 1.5
        return borrower

def aadhaar_key(aadhaar_number):
    return hashlib.sha256(aadhaar_number.encode()).hexdigest()

def password_hash(pw):
    return hashlib.md5(pw.encode()).hexdigest()
