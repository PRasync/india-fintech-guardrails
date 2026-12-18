class LoanFlow:
    STEPS = ["kyc", "offer", "key_fact_statement", "esign", "disburse"]

    def show_kfs(self, loan):
        return render("kfs.html", apr=loan.apr, fees=loan.fees)

    def cooling_off_exit(self, loan):
        return loan.principal + loan.proportionate_apr()

    def grievance_contact(self):
        return {"nodal_officer": "Grievance Redressal Officer", "email": "gro@fairloan.example"}

    def disburse(self, loan_id, borrower_id):
        audit_log.append("loan.disbursed", loan_id=loan_id, prev_hash=audit_log.head())
