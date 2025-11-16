# Personal AI Assistant

A fully personalized, local AI assistant powered by Ollama that learns and adapts to your preferences, communication style, and behavior patterns.

## 📚 Documentation

- **[Deployment Guide](DEPLOYMENT.md)** - Deploy backend with Docker or cloud platforms
- **[Mobile Integration](MOBILE_INTEGRATION.md)** - Build React Native/Expo mobile app
- **[API Documentation](API_DOCS.md)** - REST API reference
- **[Time Reminders API](TIME_REMINDERS_API.md)** - Time-based reminders documentation

## 🌟 Features

### Core Capabilities

- **Intelligent Task Management**: Add, complete, and track todos with natural language
- **Semantic Memory**: Store and retrieve information with both structured SQL and vector search
- **Location-Based Reminders**: Set reminders triggered by GPS coordinates
- **User Profile Management**: Maintain detailed personal information
- **Voice Interface**: Speech-to-text with Whisper, text-to-speech responses
- **Conversation Memory**: Maintains context across conversations

### 🎯 Personalization (NEW!)

- **Personality Modeling**: Analyzes your communication style (formal/casual) and adapts responses
- **Preference Learning**: Learns your active hours, response length preferences, and common activities
- **Proactive Suggestions**: Context-aware recommendations based on time of day and patterns
- **Adaptive Communication**: Automatically adjusts verbosity and tone to match your style

### 🤖 Advanced AI Features

- **Intent Classification**: Fast routing with keyword matching + LLM fallback
- **ReAct Agent Pattern**: Reasoning + Acting for complex multi-step tasks
- **Tool Auto-Registration**: Decorator-based system for seamless tool integration
- **Parameter Validation**: Automatic type coercion and validation for tool calls

## 🏗️ Architecture

```
personal-assistant/
├── agent.py                    # Main agent orchestration with ReAct pattern
├── server.py                   # FastAPI REST API server
├── tools.py                    # Tool implementations (auto-registered)
├── config.py                   # Centralized configuration
├── core/
│   ├── decorators.py          # @tool decorator & ToolRegistry
│   └── intent_classifier.py  # Fast intent detection
├── personalization/
│   ├── personality.py         # User personality modeling
│   ├── preferences.py         # Preference learning system
│   └── suggestions.py         # Proactive suggestion engine
├── services/
│   ├── llm.py                 # Ollama LLM integration
│   ├── memory.py              # Unified SQL + ChromaDB memory
│   ├── tts.py                 # Text-to-speech engine
│   └── audio.py               # Audio processing & cleanup
├── database/
│   ├── setup.py               # Database initialization
│   ├── connection.py          # Context manager for DB connections
│   └── maintenance.py         # Cleanup & optimization
├── prompts/
│   ├── agent_prompts.py       # Agent system prompts
│   └── chat_prompts.py        # Chat system prompts with personalization
└── utils/
    ├── logger.py              # Structured logging system
    ├── parsers.py             # JSON parsing utilities
    └── text.py                # Text normalization

```

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- [Ollama](https://ollama.ai/) installed and running
- CUDA-capable GPU (optional, for faster processing)

### Installation

1. **Clone the repository**

```bash
git clone https://github.com/SuyeshJadhav/Personal-Assistant.git
cd Personal-Assistant
```

2. **Install dependencies**

```bash
pip install -r requirements.txt
```

3. **Pull Ollama models**

```bash
ollama pull llama3.2
ollama pull phi3:mini
```

4. **Initialize database**

```bash
python -c "from database.setup import initialize_memory; initialize_memory()"
```

5. **Start the server**

```bash
python server.py
```

The API will be available at `http://localhost:8000`

### Docker Deployment (Recommended)

```bash
# Copy environment template
cp .env.example .env

# Edit .env and set API_KEY if needed

# Build and run
docker-compose up -d

# View logs
docker-compose logs -f
```

See [DEPLOYMENT.md](DEPLOYMENT.md) for production deployment options.

### Mobile App

Build a React Native mobile app with Expo. See [MOBILE_INTEGRATION.md](MOBILE_INTEGRATION.md) for complete guide:

1. Backend runs on your server or locally
2. Expo app connects via REST API
3. Local notifications scheduled on device
4. Build APK for distribution

Quick start:

```bash
# Create Expo app
npx create-expo-app my-assistant
cd my-assistant

# Follow MOBILE_INTEGRATION.md for setup
```

## 📡 API Endpoints

### Core Endpoints

#### `POST /chat`

Main chat interface with agent reasoning

```json
{
  "message": "Add 'buy milk' to my todos",
  "history": [],
  "source": "voice",
  "home_location": "New York",
  "session_id": "user123"
}
```

#### `POST /transcribe`

Upload audio file for Whisper transcription

```bash
curl -X POST -F "audio_file=@recording.wav" http://localhost:8000/transcribe
```

### Personalization Endpoints (NEW!)

#### `GET /personality-profile`

Get learned personality profile

```json
{
  "profile": {
    "communication_style": "casual",
    "verbosity_preference": "brief",
    "top_topics": [
      ["work", 15],
      ["health", 8]
    ],
    "interaction_frequency": {
      "total_interactions": 250,
      "interactions_per_day": 8.33
    }
  }
}
```

#### `GET /preferences`

Get learned preferences with confidence scores

```json
{
  "preferences": {
    "preferred_greeting": {
      "value": "Hey",
      "confidence": 0.85,
      "evidence_count": 12
    }
  },
  "active_hours": [9, 14, 18, 20],
  "common_activities": [
    ["TODO_ADD", 45],
    ["PROFILE_QUERY", 32]
  ]
}
```

#### `GET /proactive-suggestions`

Get context-aware suggestions

```json
{
  "suggestions": [
    "You have 3 pending tasks. Would you like to review them?",
    "Great job! You completed 5 tasks today."
  ],
  "time_of_day": "morning",
  "should_suggest": true
}
```

### Other Endpoints

- `GET /` - Health check
- `GET /ping` - Server status
- `GET /todos` - Get pending todos
- `POST /complete-todo` - Mark todo as complete
- `POST /update-profile-from-doc` - Bulk profile update
- `GET /stats` - Database statistics
- `POST /check-location-reminders` - Check nearby reminders
- `GET /daily-summary` - Morning briefing

## 🛠️ Tools Available to Agent

The agent automatically discovers and uses these tools via decorator-based registration:

| Tool                         | Description                         |
| ---------------------------- | ----------------------------------- |
| `remember_fact`              | Store facts in SQL + vector memory  |
| `recall_fact`                | Retrieve specific facts             |
| `recall_memory`              | Semantic search across all memories |
| `add_todo`                   | Add tasks to todo list              |
| `get_todos`                  | Get pending tasks                   |
| `complete_todo`              | Mark task as done                   |
| `add_location_reminder`      | Set GPS-based reminder              |
| `lookup_coordinates`         | Geocode location names              |
| `update_user_profile`        | Update profile attributes           |
| `retrieve_all_profile_facts` | Get complete profile                |
| `verify_fact`                | Mark facts as correct/incorrect     |

## ⚙️ Configuration

Edit `config.py` to customize:

```python
# Database
DB_FILE = "assistant_memory.db"

# Models
DEFAULT_LLM_MODEL = "llama3.2"
AGENT_LLM_MODEL = "llama3.2"
CHAT_LLM_MODEL = "llama3.2"
WHISPER_MODEL_SIZE = "base"

# Paths
TEMP_AUDIO_DIR = "temp_audio"
CHROMA_DB_PATH = "chroma_db"

# Agent
MAX_AGENT_ITERATIONS = 10

# CORS
CORS_ORIGINS = ["*"]
```

## 📊 Database Schema

### Core Tables

- `memory` - Structured facts storage
- `todos` - Task management
- `user_profile` - Personal information with verification
- `conversations` - Chat history
- `location_reminders` - GPS-triggered reminders
- `corrections` - User corrections for learning

### Personalization Tables (NEW!)

- `interaction_log` - Every interaction with metadata
- `learned_preferences` - Preferences with confidence scores

### Vector Store

- **ChromaDB** - Semantic memory with embeddings

## 🎨 Personalization in Action

### Scenario: New User

**Day 1-3**: Uses neutral style, moderate detail

- System learns: User writes short messages, active at 9pm
- Preferences stored with confidence scores

**Day 4+**: Adapts to user

- Brief responses (learned preference)
- No suggestions before 6pm (respects active hours)

### Scenario: Formal User

**User**: "Could you please add a task for tomorrow's meeting?"

- System detects formal indicators
- Future responses: Professional tone, proper grammar

### Scenario: Task-Focused User

**Pattern**: User frequently adds/completes todos

- System learns: "This user is task-oriented"
- Proactive: "Want to review your task list?"

## 📝 Logging

Structured logging with multiple levels:

```python
from utils.logger import get_logger

logger = get_logger(__name__)
logger.info("Normal operation")
logger.debug("Detailed debugging")
logger.warning("Potential issue")
logger.error("Error occurred")
```

Logs stored in: `logs/assistant_YYYYMMDD.log`

## 🧪 Development

### Adding a New Tool

Use the `@tool` decorator for automatic registration:

```python
from core.decorators import tool

@tool(name="my_tool")
def my_tool(param1: str, param2: int) -> str:
    """
    Tool description for LLM.
    - param1: Description
    - param2: Description
    """
    # Implementation
    return "Result"
```

The tool is automatically:

- Registered in the ToolRegistry
- Available to the agent
- Documented with extracted type hints

### Project Structure Principles

- **Singleton Pattern**: Shared resources (MemoryManager, ToolRegistry)
- **Decorator Pattern**: Tool registration, personalization features
- **Context Managers**: Database connections
- **Type Hints**: Throughout for better IDE support

## 🔄 Recent Updates (Refactoring Phases)

### Phase 3: Memory Consolidation ✅

- Unified MemoryManager (SQL + ChromaDB)
- Created centralized `config.py`
- Eliminated duplicate instantiations

### Phase 4: Tool Auto-Registration ✅

- Created `@tool` decorator system
- Eliminated 120+ lines of manual definitions
- Automatic parameter extraction

### Phase 5: Agent Reasoning ✅

- Added intent classification layer
- Improved prompts with better examples
- Enhanced parameter validation

### Phase 6: Personalization Features ✅

- Created personality engine
- Preference learning system
- Proactive suggestion engine
- 3 new API endpoints

### Phase 7: File Cleanup ✅

- Deleted legacy archive/ directory
- Fixed import paths
- Renamed typo files

### Phase 8: Logging System ✅

- Created structured logging
- Replaced 50+ print statements
- File + console handlers with colors

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📜 License

This project is licensed under the MIT License.

## 🙏 Acknowledgments

- [Ollama](https://ollama.ai/) - Local LLM inference
- [FastAPI](https://fastapi.tiangolo.com/) - Web framework
- [ChromaDB](https://www.trychroma.com/) - Vector database
- [Whisper](https://github.com/openai/whisper) - Speech recognition

## 📧 Contact

Suyesh Jadhav - [@SuyeshJadhav](https://github.com/SuyeshJadhav)

Project Link: [https://github.com/SuyeshJadhav/Personal-Assistant](https://github.com/SuyeshJadhav/Personal-Assistant)
