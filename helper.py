import ollama
import json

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
    return response.split('\n')[0].strip().strip('"').strip("'")

def extract_entities(user_input: str) -> dict:
    """Uses the LLM to extract key-value pairs from the user input as a JSON object.

	Args:
		user_input (str): The user's input text.

	Returns:
		dict: A dictionary containing the extracted entities with keys "key" and "value".
	"""
    
    system_prompt = """
    You are an entity extraction expert. From the user's text. extract the key and the value that they want to remember.
    Respond in  ONLY a valid JSON object in the format {"key": "...", "value": "..."}.
    Do not add any other text, explanations, or markdown.
    
    Example 1:
    User: "remember that my cat's name is Poki"
    {"key":"my cat's name", "value": "Poki"}
    
    Example 2:
    User: "My birthday is on January 28th"
    {"key": "my birthday", "value": "January 28th"}
    """
    
    messages = [
        {'role': 'system', 'content': system_prompt},
        {'role': 'user', 'content': user_input}    
    ]
    
    response = ask_llm(messages)
    
    # Try to parse the LLM's response as JSON.
    try:
        return json.loads(response)
    except json.JSONDecodeError:
        # If the LLM fails to return a valid JSON, return an empty dictionary.
        print(f"Warning: Could not decode JSON from LLM response: {response}")
        return {}

def extract_main_subject(user_input: str) -> str:
    """Extract the main subject from the user's text
    This helps create a consistent key for both remembering and recalling fact.

    Args:
        user_input (str): _description_

    Returns:
        str: _description_
    """
    
    prompt = [
        {'role': 'system', 'content': "You are an entity extraction expert. From the user's text, extract the main subject they are talking or asking about. For example, from 'what is my son's name?', the subject is 'my son's name'. From 'remember my car is blue', the subject is 'my car'. Respond with ONLY the subject."},
        {'role': 'user', 'content': user_input}
    ]
    
    # We clean the output thoroughly to ensure consistency.
    subject = ask_llm(prompt).strip().strip('"').strip("'")
    return subject