import json
import shutil
import uuid
import pathlib
import os
from fastapi import FastAPI, UploadFile, File
from fastapi.responses import FileResponse
from pydantic import BaseModel
from faster_whisper import WhisperModel

# --- MODULE IMPORTS ---
from database.setup import initialize_memory
from database.stats import get_database_stats
from services.llm import ask_llm
from services.tts import tts_engine
from services.audio import start_audio_cleanup_thread
from agent import run_agent
from tools import get_todos, complete_todo, update_user_profile
from features import CuriosityEngine, ProactiveAssistant, ContextEngine

# Ensure temp directories exist
pathlib.Path("temp_audio").mkdir(parents=True, exist_ok=True)
pathlib.Path(".").mkdir(exist_ok=True)

# --- STARTUP SERVICES ---
print("Loading Whisper model...")
whisper_model = WhisperModel("base", device="cuda", compute_type="int8_float16")
print("Whisper model loaded.")

# Initialize Database & Background Threads
initialize_memory()
start_audio_cleanup_thread()

app = FastAPI()

# --- DATA MODELS ---
class ChatRequest(BaseModel):
    message: str
    history: list[dict] = []
    source: str = "voice"
    home_location: str | None = None
    session_id: str | None = None

class ToDoRequest(BaseModel):
    task: str

class ProfileRequest(BaseModel):
    document: str

class LocationCheckRequest(BaseModel):
    latitude: float
    longitude: float
    radius: int = 500

# --- CORE ENDPOINTS ---

@app.get("/")
def read_root():
    return {"Hello": "JARVIS is Online"}

@app.get("/ping")
def ping_server():
    return {"status": "ok"}

@app.post("/chat")
def handle_chat(request: ChatRequest):
    """
    Main chat endpoint. Uses the Agent to decide on actions.
    """
    user_input = request.message
    messages = request.history
    
    # 1. Run the Agent
    response_text, is_chat = run_agent(user_input, messages, request.home_location)
    
    # 2. Update local history (optional, since client manages it usually)
    messages.append({'role': 'user', 'content': user_input})
    messages.append({'role': 'assistant', 'content': response_text})
    
    # 3. Generate Audio (TTS) if source is voice
    audio_url = None
    if request.source == "voice":
        audio_filename = f"{uuid.uuid4()}.wav"
        audio_path = f"temp_audio/{audio_filename}"
        tts_engine.save_to_file(response_text, audio_path)
        audio_url = f"/audio/{audio_filename}"
          
    return {
        "response": response_text, 
        "history": messages, 
        "audio_url": audio_url
    }

@app.post("/transcribe")
async def handle_transcribe(audio_file: UploadFile = File(...)):
    """
    Transcribes uploaded audio using Whisper.
    """
    temp_audio_path = "temp_audio_file.wav"
    
    with open(temp_audio_path, "wb") as buffer:
        shutil.copyfileobj(audio_file.file, buffer)
    
    segments, _ = whisper_model.transcribe(temp_audio_path, language="en")
    full_text = "".join(segment.text for segment in segments).strip()
    
    return {"transcription": full_text}

@app.get("/audio/{filename}")
async def get_audio_file(filename: str):
    return FileResponse(f"temp_audio/{filename}", media_type="audio/wav")

# --- TODO ENDPOINTS ---

@app.get("/todos")
def get_pending_todos_endpoint():
    tasks = get_todos()
    return {"todos": tasks}

@app.post("/complete-todo")
def handle_complete_todo(request: ToDoRequest):
    response_message = complete_todo(request.task)
    status = "success" if "Great" in response_message else "error"
    return {'status': status, "message": response_message}

# --- PROFILE & MEMORY ENDPOINTS ---

@app.post("/update-profile-from-doc")
async def update_profile_from_doc(request: ProfileRequest):
    """
    Ingests a text document to update the user profile.
    """
    ingestion_prompt = f"""
    Extract key user facts (name, job, preferences, etc.) from this text.
    Respond ONLY with a valid JSON object {{ "key": "value" }}.
    
    Text: "{request.document}"
    """
    try:
        from utils.parsers import extract_json_with_validation
        response = ask_llm([{"role": "user", "content": ingestion_prompt}], model="phi3:medium")
        facts = extract_json_with_validation(response)
        
        if not facts:
            return {"status": "error", "message": "Could not extract JSON facts."}

        count = 0
        for key, value in facts.items():
            # Set confidence lower for bulk ingestion
            update_user_profile(key, str(value), source="doc_ingest", confidence=0.8)
            count += 1

        return {"status": "success", "message": f"Updated {count} facts."}
    except Exception as e:
        return {"status": "error", "message": str(e)}

# --- ADVANCED FEATURES (Merged) ---

@app.get("/stats")
def get_assistant_stats():
    return get_database_stats()

@app.get("/proactive-question")
def get_curiosity_question():
    """
    Triggered by client on startup to see if JARVIS is curious.
    """
    engine = CuriosityEngine()
    question = engine.get_proactive_question()
    return {"has_question": bool(question), "question": question}

@app.post("/check-location-reminders")
def check_location_reminders(request: LocationCheckRequest):
    """
    Checks if user is near a pending geo-reminder.
    """
    engine = ContextEngine()
    location = {"latitude": request.latitude, "longitude": request.longitude}
    reminders = engine.get_nearby_reminders(location, request.radius)
    return {"reminders": reminders}

@app.get("/daily-summary")
def get_daily_summary():
    """
    Generates a morning briefing using LLM + Database.
    """
    # Fetch raw data
    stats = get_database_stats()
    todos = get_todos()
    
    prompt = f"""
    Generate a friendly morning summary for the user.
    - Pending Tasks: {len(todos)} items ({', '.join(todos[:3])}...)
    - Total Memories: {stats.get('memory', 0)} facts
    
    Keep it encouraging and under 50 words.
    """
    summary = ask_llm([{"role": "user", "content": prompt}], model='llama3.2')
    return {"summary": summary}