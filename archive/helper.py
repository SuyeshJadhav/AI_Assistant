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
    
    ---
    Examples:

    User: "Hey, what's up?"
    Assistant: CHAT

    User: "My flight number is AC123"
    Assistant: REMEMBER_FACT

    User: "What is my flight number?"
    Assistant: RECALL_FACT

    User: "Add buy groceries to my list"
    Assistant: ADD_TODO

    User: "Show me my to-do list"
    Assistant: GET_TODOS

    User: "I finished buying the groceries"
    Assistant: COMPLETE_TODO
    
    User: "Got milk from the store"
    Assistant: COMPLETE_TODO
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

def analyse_fact_query(user_input: str) -> dict:
    """Analyzes user input to extract entity, attribute, and value.
    If the user is asking a question, the 'value' will be null.

    Args:
        user_input (str): _description_

    Returns:
        dict: _description_
    """
    system_prompt = """
    You are an expert at analyzing text to extract a relationship between an entity, its attribute, and its value.
    The "entity" is the main subject or owner of the property.
    The "attribute" is the property itself.
    If a component is missing because the user is asking a question, set its value to null.
    Respond with ONLY a valid JSON object.

    Example 1 (Statement):
    User: "My favorite color is blue"
    {"entity": "me", "attribute": "favorite color", "value": "blue"}

    Example 2 (Question):
    User: "What is my favorite color?"
    {"entity": "me", "attribute": "favorite color", "value": null}

    Example 3 (Statement):
    User: "The car's make is Toyota"
    {"entity": "the car", "attribute": "make", "value": "Toyota"}
    
    Example 4 (Question):
    User: "What is the car's make?"
    {"entity": "the car", "attribute": "make", "value": null}
    """
    
    messages = [
        {'role': 'system', 'content': system_prompt},
        {'role': 'user', 'content': user_input}
    ]
    
    response = ask_llm(messages)
    
    try:
        return json.loads(response)
    except json.JSONDecodeError:
        print(f"Warning: Could not decode JSON from LLM response: {response}")
        return {}

def normalize_entity(entity: str) -> str:
    """Normalizes an entity string by converting it to lower case and removing leading articles.

    Args:
        entity (str): The entity string to normalize.

    Returns:
        str: The normalized entity string.
    """
    normalized_entity = entity.lower().strip()
    articles = ['the ', 'a ', 'an ']
    for article in articles:
        if normalized_entity.startswith(article):
            normalized_entity = normalized_entity[len(article):]
            break
    return normalized_entity

import pyttsx3

class TextToSpeech:
    def __init__(self):
        self.engine = pyttsx3.init()
        # You can customize properties like voice and rate if you want
        # For example, to see available voices:
        # voices = self.engine.getProperty('voices')
        # self.engine.setProperty('voice', voices[1].id) 
        
    def speak(self, text):
        self.engine.say(text)
        self.engine.runAndWait()

# Create a single, shared instance of the TTS engine
tts_engine = TextToSpeech()

def extract_todo_task(user_input: str) -> str:
    """Extracts the specific task from a user's to-do command."""
    system_prompt = """
    You are an expert at extracting the core task from a user's command.
    Given the user's input, identify and return ONLY the task itself.

    Example 1:
    User: "add a to-do to call mom tomorrow"
    call mom tomorrow

    Example 2:
    User: "remind me to buy groceries"
    buy groceries

    Example 3:
    User: "add buy milk to my list"
    buy milk
    """
    messages = [
        {'role': 'system', 'content': system_prompt},
        {'role': 'user', 'content': user_input}
    ]
    
    response = ask_llm(messages)
    return response.strip()