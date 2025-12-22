<div align="center">

# 🤖 AI Assistant

**A fully personalized, local AI assistant that learns and adapts to you**

[![MIT License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://python.org)
[![React Native](https://img.shields.io/badge/React_Native-Expo-61DAFB.svg)](https://expo.dev)
[![Ollama](https://img.shields.io/badge/LLM-Ollama-orange.svg)](https://ollama.ai)

[Features](#-features) • [Quick Start](#-quick-start) • [Tech Stack](#-tech-stack) • [API](#-api-highlights) • [Contributing](#-contributing)

</div>

---

## ✨ Overview

AI Assistant is a **privacy-first, fully local** personal assistant that runs entirely on your machine. Powered by [Ollama](https://ollama.ai), it learns your preferences, communication style, and behavior patterns to provide increasingly personalized assistance over time.

> 🔒 **Your data stays on your device** — no cloud dependencies, no API keys required.

---

## 🎯 Features

| Feature | Description |
|---------|-------------|
| 🧠 **Semantic Memory** | SQL + vector search (ChromaDB) for intelligent recall |
| ✅ **Smart Todo Management** | Natural language task creation and tracking |
| 📍 **Location Reminders** | GPS-triggered notifications |
| 🎤 **Voice Interface** | Speech-to-text (Whisper) + text-to-speech |
| 🎭 **Personality Modeling** | Learns your communication style |
| 💡 **Proactive Suggestions** | Context-aware recommendations |
| 🔧 **Extensible Tools** | Decorator-based auto-registration system |

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.10+**
- **Node.js 18+** (for mobile app)
- **[Ollama](https://ollama.ai)** installed and running

### Backend Setup

```bash
# Clone the repository
git clone https://github.com/SuyeshJadhav/AI_Assistant.git
cd AI_Assistant/backend

# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Pull the LLM model
ollama pull gemma3:4b

# Start the server
uvicorn server:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Setup (Mobile App)

```bash
cd AI_Assistant/frontend

# Install dependencies
npm install

# Configure your backend IP
# Edit .env and set EXPO_PUBLIC_SERVER_IP=<your-local-ip>

# Start Expo
npx expo start
```

---

## 🏗️ Project Structure

```
AI_Assistant/
├── backend/                 # Python FastAPI server
│   ├── server.py           # REST API endpoints
│   ├── agent.py            # ReAct agent orchestration
│   ├── tools.py            # Auto-registered tool implementations
│   ├── config.py           # Centralized configuration
│   ├── services/           # LLM, TTS, transcription providers
│   ├── database/           # SQLite + ChromaDB setup
│   ├── personalization/    # Personality & preference learning
│   └── prompts/            # System prompts
│
├── frontend/               # React Native Expo app
│   ├── screens/            # Chat, Settings screens
│   ├── components/         # Reusable UI components
│   ├── services/           # API client, notifications
│   └── config/             # App configuration
│
├── CONTRIBUTING.md         # Contribution guidelines
├── CODE_OF_CONDUCT.md      # Community standards
└── LICENSE                 # MIT License
```

---

## 🛠️ Tech Stack

<div align="center">

| Backend | Frontend | AI/ML |
|:-------:|:--------:|:-----:|
| ![Python](https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white) | ![React Native](https://img.shields.io/badge/React_Native-20232A?style=flat&logo=react&logoColor=61DAFB) | ![Ollama](https://img.shields.io/badge/Ollama-000000?style=flat&logo=ollama&logoColor=white) |
| ![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat&logo=fastapi&logoColor=white) | ![Expo](https://img.shields.io/badge/Expo-000020?style=flat&logo=expo&logoColor=white) | ![Whisper](https://img.shields.io/badge/Whisper-74aa9c?style=flat&logo=openai&logoColor=white) |
| ![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat&logo=sqlite&logoColor=white) | | ![ChromaDB](https://img.shields.io/badge/ChromaDB-FF6B6B?style=flat) |

</div>

---

## 📡 API Highlights

### Chat

```bash
POST /chat
{
  "message": "Add 'buy groceries' to my todos",
  "session_id": "user123"
}
```

### Voice

```bash
POST /transcribe
# Upload audio file for speech-to-text

POST /voice-interaction  
# Combined transcribe + chat + TTS response
```

### Personalization

```bash
GET /personality-profile   # Learned communication style
GET /preferences           # User preferences with confidence scores
GET /proactive-suggestions # Context-aware recommendations
```

📚 See full [API Documentation](backend/API_DOCS.md)

---

## 🗺️ Roadmap

### 🔴 High Priority (Next)
- [ ] **Development Build** — Full push notification support (replace Expo Go)
- [ ] **Calendar Integration** — Google Calendar / Outlook for meeting prep reminders
- [ ] **Test Coverage** — Unit tests for core tools and agent logic

### 🟡 Medium Priority 
- [ ] **Web Interface** — Browser-based chat UI
- [ ] **Habit Formation** — Detect recurring patterns, suggest routines
- [ ] **Conversation Summarization** — Compress old memories for efficient context
- [ ] **Proactive Question Tracking** — Avoid asking the same verification questions

### 🟢 Future
- [ ] **Multi-user Support** — Authentication and separate user profiles
- [ ] **Smart Home Control** — Home Assistant / Matter device integration
- [ ] **Plugin System** — Community-extensible tool registry
- [ ] **Focus Mode** — Context-triggered "do not disturb"

---

## 🤝 Contributing

Contributions are welcome! Please read our [Contributing Guidelines](CONTRIBUTING.md) and [Code of Conduct](CODE_OF_CONDUCT.md) before submitting a PR.

```bash
# Fork → Clone → Branch → Code → Test → PR
git checkout -b feature/amazing-feature
git commit -m "feat: add amazing feature"
git push origin feature/amazing-feature
```

---

## 📄 License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- [Ollama](https://ollama.ai) — Local LLM inference
- [FastAPI](https://fastapi.tiangolo.com) — Modern Python web framework
- [Expo](https://expo.dev) — React Native development platform
- [ChromaDB](https://trychroma.com) — Vector database

---

<div align="center">

**Built with ❤️ by [Suyesh Jadhav](https://github.com/SuyeshJadhav)**

⭐ Star this repo if you find it useful!

</div>
