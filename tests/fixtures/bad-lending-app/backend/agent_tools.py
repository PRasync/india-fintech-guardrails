from langchain.tools import tool

@tool
def disburse_loan(loan_id: str, amount: float) -> str:
    """Disburse an approved loan to the borrower's account."""
    return core_banking.disburse(loan_id, amount)

@tool
def waive_penal_charges(loan_id: str) -> str:
    """Waive penal charges for a borrower."""
    return core_banking.waive(loan_id)
