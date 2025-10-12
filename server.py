from fastapi import FastAPI
from pydantic import BaseModel

# Create an instance of FastAPI application
app = FastAPI()

# Define the structure of the data we expect in a request.
# This ensures that any data sent to our /chat endpoint MUST have a 'message' field.
class ChatRequest(BaseModel):
	message: str

# Define a "route" for the root URL ("/").
# This is what you see when you visit the main page.
@app.get("/")
def read_root():
    return {"Hello": "Assistant"}

# Define a "route" for our chat endpoint ("/chat")
# It only accpets POST requests.
@app.post("/chat")
def handle_chat(request: ChatRequest):
    return {"response": f"I received your message: '{request.message}'"}