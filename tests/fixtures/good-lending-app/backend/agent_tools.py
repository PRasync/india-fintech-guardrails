from langchain.tools import tool

@tool
def disburse_loan(loan_id: str) -> str:
    """Queue a disbursal for maker-checker approval. Never disburses directly."""
    return approvals.create(action="disburse", loan_id=loan_id, requires_approval=True)
