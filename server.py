from fastapi import FastAPI
from pydantic import BaseModel
from helper import analyse_fact_query, ask_llm, classify_intent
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
		request (ChatRequest): The incoming chat request containing the user's message and conversation history.

	Returns:
		dict: A dictionary containing the assistant's response and the updated conversation history.
	"""    
    user_input = request.message
    messages = request.history
    
    # Step 1: Classifiy the user's intent.
    intent = classify_intent(user_input)
    
    # Step 2: Act based on the classified intent.
    if "REMEMBER_FACT" in intent:
        details = analyse_fact_query(user_input)
        
        if details.get("entity") and details.get("attribute") and details.get("value"):
            response_text = remember_fact(details["entity"], details["attribute"], details["value"])
        else:
            response_text = "I understood you want to remember something, but I couldn't figure out exactly what."
    
    elif "RECALL_FACT" in intent:
        details = analyse_fact_query(user_input)
        
        if details.get("entity") and details.get("attribute"):
            fact = recall_fact(details["entity"], details["attribute"])
            if fact:
                response_text = f"As far as I know, the {details['attribute']} of '{details['entity']}' is '{fact}'."
            else:
                response_text = f"I'm sorry, I don't have a memory about the {details['attribute']} of '{details['entity']}'."
        else:
            response_text = "I understood you were asking a question, but I couldn't figure out the subject."
    
    elif "ADD_TODO" in intent:
        response_text = "(TODO logic not implemented yet.)"
    
    elif "GET_TODOS" in intent:
        response_text = "(GET_TODOS logic not implemented yet.)"
    
    elif "CHAT" in intent:
        messages.append({'role': 'user', 'content': user_input})
        assistant_response = ask_llm(messages)
        messages.append({'role': 'assistant', 'content': assistant_response})
        response_text = assistant_response
        
    else:
        response_text = f"I'm not sure how to handle that. (Unknown Intent: {intent})"
    
    
    return {"response": response_text, "history": messages}