import ollama

def ask_llm(prompt_messages, model="llama3.2"):
    """Send messages to Ollama LLM and get a response."""
    try:
        response = ollama.chat(model=model, messages=prompt_messages)
        return response['message']['content']
    except Exception as e:
        print(f"[LLM Error] {e}")
        return "I encountered an error generating a response."