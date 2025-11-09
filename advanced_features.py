import json
from fastapi import FastAPI, UploadFile, File
from pydantic import BaseModel
from agent import run_agent
from helper import ask_llm
from memory import initialize_memory
from tools import get_todos, complete_todo
from faster_whisper import WhisperModel
from tools import update_user_profile
import shutil
import uuid
from fastapi.responses import FileResponse
import pyttsx3
import os
import glob
import pathlib
import threading
import time

# Ensure temp directories exist
pathlib.Path("temp_audio").mkdir(parents=True, exist_ok=True)
pathlib.Path(".").mkdir(exist_ok=True)

# Initialize the TTS engine
tts_engine = pyttsx3.init()

# LOAD WHISPER MODEL ON STARTUP
print("Loading Whisper model...")
whisper_model = WhisperModel("base", device="cuda", compute_type="int8_float16")
print("Whisper model loaded.")

initialize_memory()

# Create an instance of FastAPI application
app = FastAPI()

# How old a file can be (in seconds) before we delete it
MAX_FILE_AGE = 3600 # 1 hour

CLEANUP_INTERVAL = 1800  # 30 minutes

def periodic_cleanup():
    """
    This function runs in a separated thread, periodically delecting
    old audio files from the temp_audio directory.
    """
    print("Starting periodic cleanup thread...")
    while True:
        try:
            files = glob.glob("temp_audio/*.wav")
            current_time = time.time()
            
            for f in files:
                file_age = current_time - os.path.getmtime(f)
                if file_age > MAX_FILE_AGE:
                    os.remove(f)
                    print(f"[Cleanup] Deleted old file: {f}")
            
            time.sleep(CLEANUP_INTERVAL)
        
        except Exception as e:
            print(f"Error during periodic cleanup thread: {e}")
            #Sleep for short time before retrying
            time.sleep(60)

# --- START THE BACKGROUND CLEANUP THREAD ---
cleanup_thread = threading.Thread(target=periodic_cleanup, daemon=True)
cleanup_thread.start()
            
# --- UPDATE THE REQUEST MODEL ---
# The client will now send its conversation history with each request.
class ChatRequest(BaseModel):
    message: str
    history: list[dict] = []
    source: str = "voice"  # New field to indicate source type
    home_location: str | None = None  # New optional field for home location

# Define a request model for to-do tasks
class ToDoRequest(BaseModel):
    task: str

# Define a request model for user profile document ingestion
class ProfileRequest(BaseModel):
    document: str
    
# Define a "route" for the root URL ("/").
# This is what you see when you visit the main page.
@app.get("/")
def read_root():
    return {"Hello": "Assistant"}

# Define a "route" for our ping endpoint ("/ping")
@app.get("/ping")
def ping_server():
    """A simple endpoint to check if the server is running."""
    return {"status": "ok"}
    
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
    
    # 1. Run the agent brain
    # The agent decided to chat or use a tool and returns the response
    response_text, is_chat = run_agent(user_input, messages, request.home_location)
    
    # 2. Update conversation history
    messages.append({'role': 'user', 'content': user_input})
    messages.append({'role': 'assistant', 'content': response_text})
    
    # 3. Handle TTS
    if request.source == "voice":
        # Only generate audio response for voice requests
        # Generate a unique filename for the audio  response
        audio_filename = f"{uuid.uuid4()}.wav"
        audio_path = f"temp_audio/{audio_filename}"
        
        tts_engine.save_to_file(response_text, audio_path)
        tts_engine.runAndWait()
        
        # The URL the mobile app will use to fetch the audio file
        audio_url = f"/audio/{audio_filename}"
    else:
        audio_url = None
          
    # Return text AND audio URL in the response
    return {
        "response": response_text, 
        "history": messages, 
        "audio_url": audio_url
    }

# Define a "route" for our audio transcription endpoint ("/transcribe")
@app.post("/transcribe")
async def handle_transcribe(audio_file: UploadFile = File(...)):
    """This endpoint accepts audio file and returns the transcribed text."""
    
    # Define a temporary file path to save the uploaded audio file
    temp_audio_path = "temp_audio_file.wav"
    
    # Save the uploaded file to the temporary path
    with open(temp_audio_path, "wb") as buffer:
        shutil.copyfileobj(audio_file.file, buffer)
    
    print("Audio file saved. Starting transcription...")
    
    # Use the Whisper model to transcribe the audio file
    segments, _ = whisper_model.transcribe(temp_audio_path, language="en")
    
    # Join all the transcribed segments into a single string
    full_text = "".join(segment.text for segment in segments).strip()
    
    print(f"Transcription completed. {full_text}")
    
    # Return the transcribed text as JSON response
    return {"transcription": full_text}

# Define a "route" for our to-do retrieval endpoint ("/todos")
@app.get("/todos")
def get_pending_todos():
    """
    This endpoint fetches all 'pending' tasks from the database.
    """
    tasks = get_todos()
    return {"todos": tasks}

@app.post("/complete-todo")
def handle_complete_todo(request: ToDoRequest):
    """
    This endpoint marks a specific task as complete
    It reuses existing logic of the chat.
    """
    print(f"Received complete-todo request: {request}")
    task_text = request.task
    print(f"Completing task: {task_text}")
    response_message = complete_todo(task_text)
    
    if "Great" in response_message:
        return {'status': 'success', "message": response_message}
    else:
        return {"status": "error", "message": response_message}

@app.get("/audio/{filename}")
async def get_audio_file(filename: str):
    """Servers a generated audio file."""
    file_path = f"temp_audio/{filename}"
    return FileResponse(file_path, media_type="audio/wav")

@app.post("/update-profile-from-doc")
async def update_profile_from_doc(request: ProfileRequest):
    """
    Receives a large document, uses LLM to extract facts,
    and saves them to the user_profile database table.
    """
    print("[Server] Receieved profile document. Ingesting...")
    
    # 1. Create a prompt for LLM 
    ingestion_prompt = f"""
    You are a data extraction bot. Read the following document about a user.
    Extract all key facts about the user (their name, job, family, preferences, allergies, etc.)
    Respond ONLY with a single, valid JSON object where the keys are descriptive
    (e.g. "job_title", "son_name", "allergy_peanuts", etc.) and the values are the corresponding information.
    
    Document:
    "{request.document}"
    """
    
    # 2. Call the LLM to extract facts
    try:
        response = ask_llm([{"role": "user", "content": ingestion_prompt}], model="phi3:medium")
        # We need our JSON extractor from the agent
        from agent import extract_json_with_validation
        json_string = extract_json_with_validation(response)
        facts = json.loads(json.dumps(json_string))
        
        # 3. Save facts to the database
        count = 0
        for key, value in facts.items():
            update_user_profile(key, str(value)) # Use our new tool
            count += 1

        return {"status": "success", "message": f"Successfully updated {count} facts to your profile fields."}
    
    except Exception as e:
        print(f"[Server] Profile ingestion failed: {e}")
        return {"status": "error", "message": f"Failed to parse or save profile: {e}"}