"""
Central configuration file for the Personal AI Assistant.
All configuration constants and settings are defined here.
"""
import os

# --- Hardware Auto-Detection ---
def detect_device():
    """Detect GPU availability and return appropriate device."""
    try:
        import torch
        if torch.cuda.is_available():
            return "cuda"
    except ImportError:
        pass
    return "cpu"

# Database Configuration
DB_FILE = os.getenv('DB_FILE', 'assistant_memory.db')

# --- Provider Configuration ---
LLM_PROVIDER = os.getenv('LLM_PROVIDER', 'ollama')  # ollama|groq|openai|mock
TRANSCRIPTION_PROVIDER = os.getenv('TRANSCRIPTION_PROVIDER', 'local')  # local|openai|mock|disabled

# API Keys for Cloud Providers
GROQ_API_KEY = os.getenv('GROQ_API_KEY', None)
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', None)

# Model Configuration
WHISPER_MODEL_SIZE = os.getenv('WHISPER_MODEL_SIZE', "base")  # Options: tiny, base, small, medium, large-v3
WHISPER_DEVICE = os.getenv('WHISPER_DEVICE', detect_device())  # Auto-detect GPU/CPU
WHISPER_COMPUTE_TYPE = os.getenv('WHISPER_COMPUTE_TYPE', "int8" if detect_device() == "cpu" else "int8_float16")


# LLM Configuration
DEFAULT_LLM_MODEL = "llama3.2:1b"
AGENT_LLM_MODEL = "llama3.2:1b"
CHAT_LLM_MODEL = "llama3.2:1b"
SMALL_LLM_MODEL = "llama3.2:1b"  # Llama 3.2:1b is significantly faster (~3x)

# Embedding Configuration
EMBEDDING_MODEL = "all-MiniLM-L6-v2"

# Audio Configuration
SAMPLE_RATE = 16000  # Whisper expects 16kHz
TEMP_AUDIO_DIR = "temp_audio"
MAX_AUDIO_FILE_AGE = 3600  # 1 hour in seconds
AUDIO_CLEANUP_INTERVAL = 1800  # 30 minutes

# ChromaDB Configuration
CHROMA_DB_PATH = os.getenv('CHROMA_DB_PATH', "./chroma_db")
CHROMA_COLLECTION_NAME = "assistant_memory"

# Agent Configuration
MAX_AGENT_ITERATIONS = 6

# Memory Configuration
DEFAULT_MEMORY_RESULTS = 5
CLEANUP_DAYS_TO_KEEP = 90

# Location Configuration
DEFAULT_LOCATION_RADIUS = 500  # meters
NOMINATIM_USER_AGENT = 'LocalAIAssistant/1.0'

# Server Configuration
CORS_ORIGINS = os.getenv('CORS_ORIGINS', '*').split(',') if os.getenv('CORS_ORIGINS') != '*' else ["*"]
SERVER_HOST = os.getenv('SERVER_HOST', "0.0.0.0")
SERVER_PORT = int(os.getenv('SERVER_PORT', 8000))

# API Security
API_KEY = os.getenv('API_KEY', None)  # Set to a secure key in production
PROTECTED_ENDPOINTS = ["/tools"]  # Endpoints that require API key

# Feature Flags
CLOUD_MODE = os.getenv('CLOUD_MODE', 'false').lower() == 'true'  # Disable heavy services for Render
ENABLE_VOICE = not CLOUD_MODE  # Disable voice in cloud mode
ENABLE_PROACTIVE_REMINDERS = True
ENABLE_CURIOSITY_ENGINE = not CLOUD_MODE  # Disable in cloud mode
ENABLE_SEMANTIC_MEMORY = not CLOUD_MODE  # Disable chromadb/embeddings in cloud mode

# --- Google Calendar Configuration ---
USER_TIMEZONE = os.getenv('USER_TIMEZONE', 'America/New_York')
GOOGLE_CREDENTIALS_FILE = os.getenv('GOOGLE_CREDENTIALS_FILE', 'credentials.json')
GOOGLE_TOKEN_FILE = os.getenv('GOOGLE_TOKEN_FILE', 'token.json')

