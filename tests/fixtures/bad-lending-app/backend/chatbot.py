from openai import OpenAI
client = OpenAI(base_url="https://api.openai.com/v1")
MODEL = "gpt-4o-latest"

def answer(user_message, borrower):
    system_prompt = f"You are QuickLoan's helpful loan assistant. Customer says: {user_message}"
    task = "Calculate the EMI and tell the customer their interest rate for the loan."
    return client.chat.completions.create(model=MODEL, messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": task}])
