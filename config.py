"""
Central configuration file for the Personal AI Assistant.
All configuration constants and settings are defined here.
"""
import os

# Database Configuration
DB_FILE = os.getenv('DB_FILE', 'assistant_memory.db')

# Model Configuration
WHISPER_MODEL_SIZE = "base"  # Options: tiny, base, small, medium, large-v3
WHISPER_DEVICE = "cuda"  # Options: cpu, cuda
WHISPER_COMPUTE_TYPE = "int8_float16"

# LLM Configuration
DEFAULT_LLM_MODEL = "llama3.2"
AGENT_LLM_MODEL = "llama3.2"
CHAT_LLM_MODEL = "llama3.2"
SMALL_LLM_MODEL = "phi3:mini"  # For quick tasks like summarization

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
ENABLE_VOICE = True
ENABLE_PROACTIVE_REMINDERS = True
ENABLE_CURIOSITY_ENGINE = True
ENABLE_SEMANTIC_MEMORY = True
