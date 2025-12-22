import json
import shutil
import uuid
import pathlib
import os
from fastapi import FastAPI, UploadFile, File, HTTPException, Security, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import APIKeyHeader
from pydantic import BaseModel
import datetime

from datetime import datetime
import config
from config import (
    TEMP_AUDIO_DIR, CORS_ORIGINS, DEFAULT_LOCATION_RADIUS,
    API_KEY, PROTECTED_ENDPOINTS, TRANSCRIPTION_PROVIDER
)
from services.transcription_providers import get_transcription_provider, is_transcription_available
from database.setup import initialize_memory
from database.stats import get_database_stats
from database.optimization import optimize_database
from services.llm import ask_llm
from services.tts import tts_engine
from services.audio import start_audio_cleanup_thread
from utils.logger import server_logger as logger
from agent import run_agent
from tools import get_todos, complete_todo, update_user_profile
from features import CuriosityEngine, ProactiveAssistant, ContextEngine

# Ensure temp directories exist
pathlib.Path(TEMP_AUDIO_DIR).mkdir(parents=True, exist_ok=True)
pathlib.Path(".").mkdir(exist_ok=True)

# --- STARTUP SERVICES ---
# Initialize transcription provider (may be disabled for cloud deployment)
transcription_provider = get_transcription_provider()
if transcription_provider.is_available:
    logger.info("Transcription service ready")
else:
    logger.info(f"Transcription disabled (provider: {TRANSCRIPTION_PROVIDER})")

# Initialize Database & Background Threads
initialize_memory()
optimize_database()  # Run database optimization on startup
start_audio_cleanup_thread()

app = FastAPI()

# Add CORS middleware immediately after creating app
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API Key Security (optional middleware)
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

@app.middleware("http")
async def verify_api_key(request: Request, call_next):
    """
    Middleware to verify API key for protected endpoints.
    Only enforces if API_KEY is configured.
    """
    if API_KEY:
        # Check if this is a protected endpoint
        is_protected = any(request.url.path.startswith(endpoint) for endpoint in PROTECTED_ENDPOINTS)
        
        if is_protected:
            api_key = request.headers.get("X-API-Key")
            if api_key != API_KEY:
                return JSONResponse(
                    status_code=403,
                    content={"detail": "Invalid or missing API key"}
                )
    
    response = await call_next(request)
    return response

# --- DATA MODELS ---
class ChatRequest(BaseModel):
    message: str
    history: list[dict] = []
    source: str = "voice"
    home_location: str | None = None
    session_id: str | None = None
    latitude: float | None = None
    longitude: float | None = None

class ToDoRequest(BaseModel):
    task: str

class ProfileRequest(BaseModel):
    document: str

class LocationCheckRequest(BaseModel):
    latitude: float
    longitude: float
    radius: int = DEFAULT_LOCATION_RADIUS

class TimeReminderRequest(BaseModel):
    task: str
    datetime: str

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
    Includes personalization learning.
    """
    user_input = request.message
    messages = request.history
    
    # 1. Run the Agent (with session_id for learning and GPS for location disambiguation)
    response_text, is_chat = run_agent(
        user_input, 
        messages, 
        request.home_location,
        session_id=request.session_id,
        current_lat=request.latitude,
        current_lon=request.longitude
    )
    
    # 2. Update local history
    messages.append({'role': 'user', 'content': user_input})
    messages.append({'role': 'assistant', 'content': response_text})
    
    # 3. Store conversation in semantic memory
    try:
        from services.memory import memory_manager  # Import the singleton instance
        conversation_text = f"User: {user_input}\nAssistant: {response_text}"
        memory_manager.add_semantic_memory(
            text=conversation_text,
            metadata={
                'type': 'conversation',
                'session_id': request.session_id or 'default',
                'source': request.source
            }
        )
    except Exception as e:
        logger.error(f"Failed to store conversation in semantic memory: {e}")
    
    # 4. Generate Audio (TTS) if source is voice
    audio_url = None
    if request.source == "voice":
        audio_filename = f"{uuid.uuid4()}.mp3"
        audio_path = f"{TEMP_AUDIO_DIR}/{audio_filename}"
        tts_engine.save_to_file(response_text, audio_path)
        audio_url = f"/audio/{audio_filename}"
          
    return {
        "response": response_text, 
        "history": messages, 
        "audio_url": audio_url
    }

@app.post("/voice")
async def handle_voice_interaction(audio: UploadFile = File(...)):
    """
    Complete voice interaction: audio in → transcription → agent processing → audio out.
    This is the main endpoint frontends use for voice interaction.
    """
    # Check if transcription is available
    if not transcription_provider.is_available:
        return {
            "error": "Voice transcription is not available in this deployment",
            "transcription": "",
            "response": "Voice features are disabled. Please use the /chat endpoint for text-based interaction."
        }
    
    try:
        # 1. Save uploaded audio
        temp_audio_path = f"{TEMP_AUDIO_DIR}/upload_{uuid.uuid4()}.wav"
        with open(temp_audio_path, "wb") as buffer:
            shutil.copyfileobj(audio.file, buffer)
        
        # 2. Transcribe with provider
        transcription = transcription_provider.transcribe(temp_audio_path)
        
        if not transcription or transcription.startswith("[ERROR]"):
            return {"error": "No speech detected", "transcription": ""}
        
        # 3. Process with agent
        response_text, is_chat = run_agent(transcription, [], None, session_id=str(uuid.uuid4()))
        
        # 4. Generate TTS response
        audio_filename = f"{uuid.uuid4()}.mp3"
        audio_path = f"{TEMP_AUDIO_DIR}/{audio_filename}"
        tts_engine.save_to_file(response_text, audio_path)
        
        # 5. Store in semantic memory
        try:
            from services.memory import memory_manager
            conversation_text = f"User: {transcription}\nAssistant: {response_text}"
            memory_manager.add_semantic_memory(
                text=conversation_text,
                metadata={'type': 'voice_conversation', 'source': 'voice'}
            )
        except Exception as e:
            logger.error(f"Failed to store voice conversation: {e}")
        
        return {
            "transcription": transcription,
            "response": response_text,
            "audio_url": f"/audio/{audio_filename}"
        }
    except Exception as e:
        logger.error(f"Voice interaction error: {e}")
        return {"error": str(e), "transcription": "", "response": ""}

@app.post("/transcribe")
async def handle_transcribe(audio_file: UploadFile = File(...)):
    """
    Transcribes uploaded audio using the configured transcription provider.
    """
    # Check if transcription is available
    if not transcription_provider.is_available:
        return {
            "error": "Transcription is not available in this deployment",
            "transcription": ""
        }
    
    temp_audio_path = f"{TEMP_AUDIO_DIR}/temp_audio_file.wav"
    
    with open(temp_audio_path, "wb") as buffer:
        shutil.copyfileobj(audio_file.file, buffer)
    
    full_text = transcription_provider.transcribe(temp_audio_path)
    
    return {"transcription": full_text}

@app.get("/audio/{filename}")
async def get_audio_file(filename: str):
    media_type = "audio/mpeg" if filename.endswith(".mp3") else "audio/wav"
    return FileResponse(f"{TEMP_AUDIO_DIR}/{filename}", media_type=media_type)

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
        from config import SMALL_LLM_MODEL
        from utils.parsers import extract_json_with_validation
        response = ask_llm([{"role": "user", "content": ingestion_prompt}], model=SMALL_LLM_MODEL)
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

# --- TIME REMINDER ENDPOINTS ---

@app.get("/reminders")
def get_time_reminders_endpoint():
    """
    Get all pending time-based reminders.
    """
    from tools import get_time_reminders
    reminders = get_time_reminders()
    return {"reminders": reminders, "count": len(reminders)}


@app.post("/reminders")
def create_time_reminder(request: TimeReminderRequest):
    """
    Create a new time-based reminder.
    """
    from tools import add_time_reminder
    result = add_time_reminder(request.task, request.datetime)
    status = "success" if "✓" in result else "error"
    return {"status": status, "message": result}


@app.delete("/reminders/{reminder_id}")
def delete_time_reminder(reminder_id: int):
    """
    Cancel a time-based reminder.
    """
    from tools import cancel_time_reminder
    result = cancel_time_reminder(reminder_id)
    status = "success" if "✓" in result else "error"
    return {"status": status, "message": result}


@app.patch("/reminders/{reminder_id}/complete")
def complete_time_reminder(reminder_id: int):
    """
    Mark a time-based reminder as completed.
    """
    from database.connection import get_db_connection
    
    try:
        sql = "UPDATE time_reminders SET status = 'completed', triggered_at = ? WHERE id = ? AND status = 'pending'"
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, (datetime.datetime.now(), reminder_id))
            
            if cursor.rowcount > 0:
                conn.commit()
                return {"status": "success", "message": f"Reminder #{reminder_id} marked as completed."}
            else:
                return {"status": "error", "message": f"Could not find pending reminder with ID {reminder_id}."}
    except Exception as e:
        logger.error(f"Error completing reminder: {e}")
        return {"status": "error", "message": str(e)}

# --- TOOLS REGISTRY ENDPOINT ---

@app.get("/tools")
def get_available_tools():
    """
    Returns metadata for all registered tools.
    Protected endpoint - requires API key if configured.
    """
    import tools  # Ensure tools are imported and registered
    from core.decorators import get_registry
    
    registry = get_registry()
    tool_definitions = registry.get_tool_definitions()
    
    return {
        "tools": tool_definitions,
        "count": len(tool_definitions),
        "timestamp": datetime.now().isoformat()
    }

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
    from config import DEFAULT_LLM_MODEL
    summary = ask_llm([{"role": "user", "content": prompt}], model=DEFAULT_LLM_MODEL)
    return {"summary": summary}

# --- PERSONALIZATION ENDPOINTS ---

@app.get("/personality-profile")
def get_personality_profile():
    """
    Get the user's learned personality profile.
    """
    from personalization import get_personality_engine
    
    engine = get_personality_engine()
    profile = engine.get_personality_profile()
    
    return {"profile": profile}

@app.get("/preferences")
def get_user_preferences():
    """
    Get all learned user preferences.
    """
    from personalization import get_preference_learner
    
    learner = get_preference_learner()
    preferences = learner.get_all_preferences(min_confidence=0.5)
    active_hours = learner.get_active_hours()
    common_intents = learner.get_common_intents(limit=5)
    
    return {
        "preferences": preferences,
        "active_hours": active_hours,
        "common_activities": common_intents
    }

@app.get("/proactive-suggestions")
def get_proactive_suggestions():
    """
    Get personalized suggestions for the user.
    """
    from personalization import get_suggestion_engine
    from datetime import datetime
    
    engine = get_suggestion_engine()
    
    # Determine time of day
    hour = datetime.now().hour
    if 6 <= hour < 12:
        time_of_day = 'morning'
    elif 12 <= hour < 18:
        time_of_day = 'afternoon'
    else:
        time_of_day = 'evening'
    
    context = {'time_of_day': time_of_day}
    suggestions = engine.suggest_context_aware_actions(context)
    
    return {
        "suggestions": suggestions,
        "time_of_day": time_of_day,
        "timestamp": datetime.now().isoformat()
    }

@app.get("/check-overdue-todos")
def check_overdue_todos():
    """
    Checks for todos pending for > 7 days.
    """
    assistant = ProactiveAssistant()
    overdue_items = assistant.check_overdue_todos()
    return {"overdue_todos": overdue_items, "count": len(overdue_items)}

@app.get("/performance/stats")
def get_performance_stats():
    """
    Get performance statistics including cache metrics and database info.
    """
    from utils.performance import get_cache_stats
    import sqlite3
    import os
    
    # Get cache statistics
    cache_stats = get_cache_stats()
    
    # Get database size
    db_size_bytes = os.path.getsize(config.DB_FILE) if os.path.exists(config.DB_FILE) else 0
    db_size_mb = round(db_size_bytes / (1024 * 1024), 2)
    
    # Get database query stats
    db_stats = get_database_stats()
    
    return {
        "cache": cache_stats,
        "database": {
            "size_mb": db_size_mb,
            "stats": db_stats
        },
        "timestamp": datetime.now().isoformat()
    }

# Run server
if __name__ == "__main__":
    import uvicorn
    # Render uses PORT env var, fall back to SERVER_PORT or 8000
    port = int(os.environ.get("PORT", config.SERVER_PORT))
    uvicorn.run(app, host=config.SERVER_HOST, port=port)