from fastapi import FastAPI
from pydantic import BaseModel
from helper import ask_llm, classify_intent, extract_entities, extract_main_subject
from memory import initialize_memory, remember_fact, recall_fact, add_todo, get_todos

initialize_memory()

# Create an instance of FastAPI application
app = FastAPI()

# --- UPDATE THE REQUEST MODEL ---
# The client will now send its conversation history with each request.
class ChatRequest(BaseModel):
    message: str
    history: list[dict] = []

# Define a "route" for the root URL ("/").
# This is what you see when you visit the main page.
@app.get("/")
def read_root():
    return {"Hello": "Assistant"}

# Define a "route" for our chat endpoint ("/chat")
# It only accpets POST requests.
@app.post("/chat")
def handle_chat(request: ChatRequest):
    """This is the main endpoint that processes user input.
	It classifies intent, extracts entities, and returns a response.


	Args:
		request (ChatRequest): _description_

	Returns:
		_type_: _description_
	"""    
    user_input = request.message
    messages = request.history
    
    # Step 1: Classifiy the user's intent.
    intent = classify_intent(user_input)
    
    # Step 2: Act based on the classified intent.
    if intent == "REMEMBER_FACT":
        key = extract_main_subject(user_input)
        entities = extract_entities(user_input) # Use this for 'value'
        if key and "value" in entities:
            value = entities['value']
            response_text = remember_fact(key, value)
        else:
            response_text = "I understood you want to remember something, but I couldn't figure out exactly what."
    
    elif intent == "RECALL_FACT":        
        key_to_recall = extract_main_subject(user_input)
        fact = recall_fact(key_to_recall)
        
        if fact:
            response_text = f"I remember you told me that '{key_to_recall}' is '{fact}'."
        else:
            response_text = f"I'm sorry, I don't have a memory of '{key_to_recall}'."
    
    elif intent == "ADD_TODO":
        response_text = "(TODO logic not implemented yet.)"
    
    elif intent == "GET_TODOS":
        response_text = "(GET_TODOS logic not implemented yet.)"
    
    elif intent == "CHAT":
        messages.append({'role': 'user', 'content': user_input})
        assistant_response = ask_llm(messages)
        messages.append({'role': 'assistant', 'content': assistant_response})
        response_text = assistant_response
        
    else:
        response_text = f"I'm not sure how to handle that. (Unknown Intent: {intent})"
    
    
    return {"response": response_text, "history": messages}