import ollama
from langfuse import observe
AI_ENABLED = feature_flag("ai_assistant")
DISCLOSURE = "You're chatting with an AI assistant. Tap 'Talk to a person' any time."

@observe()
def answer(user_message):
    if not AI_ENABLED:
        return handoff_to_human()
    return ollama.chat(model="llama3.1:8b-instruct-q4_K_M", messages=[
        {"role": "system", "content": "You answer loan servicing questions. Quote figures only from tool results."},
        {"role": "user", "content": user_message}])
