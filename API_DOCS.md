# API Documentation

Complete API reference for the Personal AI Assistant.

## Base URL

```
http://localhost:8000
```

## Authentication

Currently no authentication required. For production use, implement JWT tokens.

---

## Core Endpoints

### Health Check

#### `GET /`

Check if server is running.

**Response:**

```json
{
  "Hello": "JARVIS is Online"
}
```

#### `GET /ping`

Server status check.

**Response:**

```json
{
  "status": "ok"
}
```

---

### Chat Interface

#### `POST /chat`

Main chat endpoint with agent reasoning and tool execution.

**Request Body:**

```json
{
  "message": "Add buy milk to my todos",
  "history": [
    { "role": "user", "content": "previous message" },
    { "role": "assistant", "content": "previous response" }
  ],
  "source": "voice",
  "home_location": "New York, NY",
  "session_id": "user123"
}
```

**Parameters:**

- `message` (string, required): User's input message
- `history` (array, optional): Conversation history
- `source` (string, optional): "voice" or "text", default "voice"
- `home_location` (string, optional): User's home location for context
- `session_id` (string, optional): Session ID for tracking

**Response:**

```json
{
  "response": "I've added 'buy milk' to your todo list.",
  "history": [...],
  "audio_url": "/audio/uuid.wav"
}
```

**Response Fields:**

- `response`: Assistant's text response
- `history`: Updated conversation history
- `audio_url`: URL to audio file (if source is "voice")

---

### Speech-to-Text

#### `POST /transcribe`

Transcribe audio to text using Whisper.

**Request:**

- Content-Type: `multipart/form-data`
- Body: Audio file (WAV format)

**Example (curl):**

```bash
curl -X POST \
  -F "audio_file=@recording.wav" \
  http://localhost:8000/transcribe
```

**Response:**

```json
{
  "text": "Add buy milk to my todos"
}
```

---

### Audio Files

#### `GET /audio/{filename}`

Retrieve generated audio file.

**Parameters:**

- `filename`: Audio filename from chat response

**Response:**

- WAV audio file

---

## Todo Management

### Get Todos

#### `GET /todos`

Get all pending todos.

**Response:**

```json
{
  "todos": ["Buy milk", "Call dentist", "Finish report"]
}
```

### Complete Todo

#### `POST /complete-todo`

Mark a todo as complete.

**Request Body:**

```json
{
  "task": "Buy milk"
}
```

**Response:**

```json
{
  "message": "Marked as complete: 'Buy milk'"
}
```

---

## Profile Management

### Update Profile from Document

#### `POST /update-profile-from-doc`

Bulk update user profile from text document.

**Request Body:**

```json
{
  "document": "My name is John. I live in New York. I work as an engineer."
}
```

**Response:**

```json
{
  "extracted_facts": {
    "name": "John",
    "location": "New York",
    "occupation": "engineer"
  }
}
```

---

## Personalization Endpoints

### Get Personality Profile

#### `GET /personality-profile`

Retrieve learned personality profile.

**Response:**

```json
{
  "profile": {
    "communication_style": "casual",
    "verbosity_preference": "brief",
    "top_topics": [
      ["work", 15],
      ["health", 8],
      ["learning", 5]
    ],
    "interaction_frequency": {
      "total_interactions": 250,
      "active_days": 30,
      "interactions_per_day": 8.33,
      "first_interaction": "2025-10-15 09:30:00"
    },
    "correction_patterns": ["typos", "names"]
  }
}
```

### Get Preferences

#### `GET /preferences`

Get all learned preferences with confidence scores.

**Response:**

```json
{
  "preferences": {
    "preferred_greeting": {
      "value": "Hey",
      "confidence": 0.85,
      "evidence_count": 12
    },
    "response_style": {
      "value": "casual",
      "confidence": 0.78,
      "evidence_count": 20
    }
  },
  "active_hours": [9, 14, 18, 20, 22],
  "common_activities": [
    ["TODO_ADD", 45],
    ["PROFILE_QUERY", 32],
    ["MEMORY_RECALL", 28]
  ]
}
```

### Get Proactive Suggestions

#### `GET /proactive-suggestions`

Get context-aware suggestions based on time and patterns.

**Response:**

```json
{
  "suggestions": [
    "You have 3 pending tasks. Would you like to review them?",
    "I notice you frequently manage tasks. Want to review your list?",
    "You have 2 tasks pending for over a week. Want to review or delete them?"
  ],
  "time_of_day": "morning",
  "should_suggest": true
}
```

---

## Statistics & Monitoring

### Get Database Stats

#### `GET /stats`

Get database statistics and usage metrics.

**Response:**

```json
{
  "memory": 45,
  "todos": 12,
  "completed_todos": 38,
  "conversations": 250,
  "location_reminders": 3
}
```

---

## Proactive Features

### Get Proactive Question

#### `GET /proactive-question`

Check if assistant has a proactive question based on context.

**Response:**

```json
{
  "has_question": true,
  "question": "I noticed you haven't completed 'Call dentist' from last week. Should I remove it?"
}
```

### Check Location Reminders

#### `POST /check-location-reminders`

Check for reminders near current location.

**Request Body:**

```json
{
  "latitude": 40.7128,
  "longitude": -74.006,
  "radius": 500
}
```

**Parameters:**

- `latitude` (float, required): Current latitude
- `longitude` (float, required): Current longitude
- `radius` (int, optional): Search radius in meters, default 500

**Response:**

```json
{
  "reminders": [
    {
      "task": "Buy groceries",
      "distance": 250
    }
  ]
}
```

### Get Daily Summary

#### `GET /daily-summary`

Get morning briefing with tasks and memories.

**Response:**

```json
{
  "summary": "Good morning! You have 3 pending tasks today. You've stored 45 memories. Let's make today productive!"
}
```

---

## Error Responses

All endpoints may return error responses:

### 400 Bad Request

```json
{
  "detail": "Invalid request parameters"
}
```

### 500 Internal Server Error

```json
{
  "detail": "Internal server error occurred"
}
```

---

## Rate Limiting

Currently no rate limiting implemented. For production:

- Recommend: 100 requests per minute per IP
- Chat endpoint: 20 requests per minute

---

## WebSocket Support

Not currently implemented. Future feature for real-time streaming responses.

---

## Examples

### Complete Workflow Example

```python
import requests

BASE_URL = "http://localhost:8000"

# 1. Check server status
response = requests.get(f"{BASE_URL}/ping")
print(response.json())  # {"status": "ok"}

# 2. Send chat message
chat_data = {
    "message": "Add buy milk to my todos",
    "source": "text",
    "session_id": "user123"
}
response = requests.post(f"{BASE_URL}/chat", json=chat_data)
print(response.json()["response"])

# 3. Get all todos
response = requests.get(f"{BASE_URL}/todos")
print(response.json())  # {"todos": ["buy milk", ...]}

# 4. Get personality profile
response = requests.get(f"{BASE_URL}/personality-profile")
print(response.json()["profile"])

# 5. Get proactive suggestions
response = requests.get(f"{BASE_URL}/proactive-suggestions")
print(response.json()["suggestions"])
```

---

## SDK Support

Currently no official SDK. Community contributions welcome for:

- Python client library
- JavaScript/TypeScript client
- Mobile SDKs (iOS, Android)

---

## Changelog

### v1.0.0 (Current)

- Initial release
- Core chat functionality
- Todo management
- Personalization features
- Voice interface

---

## Support

For API issues or questions:

- GitHub Issues: https://github.com/SuyeshJadhav/Personal-Assistant/issues
- Documentation: See README.md
