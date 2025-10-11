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

def classify_intent(user_input: str) -> str:
    """Uses the LLM to classify the user's intent.

	Args:
		user_input (str): The user's input text.

	Returns:
		str: The classified intent category.
	"""
    
    system_prompt = """
    You are an intent classification expert. Analyse the user's text and classify it into one of the following categories:
    - REMEMBER_FACT: The user wants to store or remember a piece of information.
    - RECALL_FACT: The user is asking a question to retrieve a known piece of information.
    - ADD_TODO: The user wants to add a new item to a to-do list.
    - GET_TODOS: The user wants to see their list of to-do items.
    - CHAT: The user is making a general statement, asking a question, or greeting.
    
    Respond with ONLY the category name and nothing else.
    """
    
    messages = [
        {'role': 'system', 'content': system_prompt},
        {'role': 'user', 'content': user_input}
	]
    
    # We use a smaller, faster model for this simple classification task.
    # This makes assistant feel more responsive.
    response = ask_llm(messages, model='phi3:mini')
    
    # .strip() removes any accidental whitespace from the LLM's response.
    return response.strip()