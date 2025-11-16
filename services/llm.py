import ollama
from config import DEFAULT_LLM_MODEL

def ask_llm(prompt_messages, model=None):
    """Send messages to Ollama LLM and get a response."""
    if model is None:
        model = DEFAULT_LLM_MODEL
    
    try:
        response = ollama.chat(model=model, messages=prompt_messages)
        return response['message']['content']
    except Exception as e:
        print(f"[LLM Error] {e}")
        return "I encountered an error generating a response."