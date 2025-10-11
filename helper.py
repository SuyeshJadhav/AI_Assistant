import ollama

def ask_llm(prompt_messages, model='llama3.2'):
    """A helper function to send messages to the LLM annd get a response.

	Args:
		prompt_messages: The messages to send to the LLM.
		model (str, optional): The model to use. Defaults to 'llama3.2'.
	"""
 
    response = ollama.chat(
        model=model,
        messages=prompt_messages
    )
    return response['message']['content']