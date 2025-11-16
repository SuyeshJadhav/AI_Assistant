# Frontend-Backend Integration Guide

## ✅ Backend Status

- **Running on**: `http://192.168.1.136:8000`
- **Local access**: `http://localhost:8000`
- **Status**: Production ready, all endpoints tested

## 🔌 Frontend Configuration

### API Base URL Setup

**Your IP Address**: `192.168.1.136`

Configure your frontend to use the backend:

```javascript
// config/api.js or config.ts
const API_BASE_URL =
  process.env.REACT_APP_API_URL || "http://192.168.1.136:8000";
const API_KEY =
  "longsecretapikeyforprivacy8u41j0c8rhfncoiudfncou3hrndcuy2i3hndocuuwoa38ewuj0qocyhbcnadmza"; // Only for /tools endpoint

export { API_BASE_URL, API_KEY };
```

### For React Native/Expo:

```typescript
// src/config/api.ts
export const API_BASE_URL = __DEV__
  ? "http://192.168.1.136:8000" // Your local IP
  : "https://your-production-url.com";

export const API_KEY =
  "longsecretapikeyforprivacy8u41j0c8rhfncoiudfncou3hrndcuy2i3hndocuuwoa38ewuj0qocyhbcnadmza";
```

### For React/Vite/Next.js:

```javascript
// .env.local
REACT_APP_API_URL=http://192.168.1.136:8000
VITE_API_URL=http://192.168.1.136:8000
NEXT_PUBLIC_API_URL=http://192.168.1.136:8000
```

---

## 📡 Available Endpoints

### Core Endpoints (No Auth Required)

#### 1. Health Check

```bash
GET http://192.168.1.136:8000/ping
```

Response:

```json
{ "status": "ok" }
```

#### 2. Chat Interface

```bash
POST http://192.168.1.136:8000/chat
Content-Type: application/json

{
  "message": "What's on my todo list?",
  "history": [],
  "source": "text",
  "session_id": "user123"
}
```

#### 3. Get Time Reminders

```bash
GET http://192.168.1.136:8000/reminders
```

#### 4. Create Time Reminder

```bash
POST http://192.168.1.136:8000/reminders
Content-Type: application/json

{
  "task": "Call mom",
  "datetime": "tomorrow at 3pm"
}
```

#### 5. Cancel Reminder

```bash
DELETE http://192.168.1.136:8000/reminders/{id}
```

#### 6. Get Todos

```bash
GET http://192.168.1.136:8000/todos
```

#### 7. Get Personality Profile

```bash
GET http://192.168.1.136:8000/personality-profile
```

### Protected Endpoint (Requires API Key)

#### Get Tools Registry

```bash
GET http://192.168.1.136:8000/tools
X-API-Key: longsecretapikeyforprivacy8u41j0c8rhfncoiudfncou3hrndcuy2i3hndocuuwoa38ewuj0qocyhbcnadmza
```

---

## 🛠️ Frontend API Client Examples

### Using Axios (React/React Native)

```javascript
// services/api.js
import axios from "axios";
import { API_BASE_URL, API_KEY } from "../config/api";

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
  timeout: 30000,
});

// Add API key for protected endpoints
const protectedClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
    "X-API-Key": API_KEY,
  },
  timeout: 30000,
});

// Reminder Services
export const reminderService = {
  getAll: () => apiClient.get("/reminders"),
  create: (task, datetime) => apiClient.post("/reminders", { task, datetime }),
  cancel: (id) => apiClient.delete(`/reminders/${id}`),
  complete: (id) => apiClient.patch(`/reminders/${id}/complete`),
};

// Chat Service
export const chatService = {
  send: (message, history = [], sessionId = "default") =>
    apiClient.post("/chat", {
      message,
      history,
      source: "text",
      session_id: sessionId,
    }),
};

// Todo Service
export const todoService = {
  getAll: () => apiClient.get("/todos"),
  complete: (task) => apiClient.post("/complete-todo", { task }),
};

// Tools Service (requires API key)
export const toolsService = {
  getAll: () => protectedClient.get("/tools"),
};

export default apiClient;
```

### Using Fetch (Vanilla JS)

```javascript
// services/api.js
const API_BASE_URL = "http://192.168.1.136:8000";
const API_KEY =
  "longsecretapikeyforprivacy8u41j0c8rhfncoiudfncou3hrndcuy2i3hndocuuwoa38ewuj0qocyhbcnadmza";

// Get reminders
async function getReminders() {
  const response = await fetch(`${API_BASE_URL}/reminders`);
  return response.json();
}

// Create reminder
async function createReminder(task, datetime) {
  const response = await fetch(`${API_BASE_URL}/reminders`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ task, datetime }),
  });
  return response.json();
}

// Send chat message
async function sendMessage(message, history = []) {
  const response = await fetch(`${API_BASE_URL}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message,
      history,
      source: "text",
      session_id: "user123",
    }),
  });
  return response.json();
}

// Get tools (protected)
async function getTools() {
  const response = await fetch(`${API_BASE_URL}/tools`, {
    headers: { "X-API-Key": API_KEY },
  });
  return response.json();
}
```

---

## 🧪 Quick Tests from Frontend

### Test Connection

```javascript
// Add this to your app initialization
async function testBackend() {
  try {
    const response = await fetch("http://192.168.1.136:8000/ping");
    const data = await response.json();
    console.log("Backend connected:", data);
  } catch (error) {
    console.error("Backend connection failed:", error);
  }
}
```

### Test Chat

```javascript
async function testChat() {
  const response = await fetch("http://192.168.1.136:8000/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message: "Hello!",
      history: [],
      source: "text",
    }),
  });
  const data = await response.json();
  console.log("Chat response:", data.response);
}
```

---

## 🐛 Troubleshooting

### CORS Errors

If you see CORS errors in browser console:

1. **Check CORS configuration** - Already configured for:

   - `http://localhost:19006` (Expo web)
   - `exp://192.168.1.136:19000` (Expo app)
   - `http://192.168.1.136:19006` (Expo web on network)
   - `http://localhost:3000` (React dev)
   - `http://localhost:8081` (React Native metro)

2. **Add your frontend URL** to `.env`:

   ```
   CORS_ORIGINS=http://localhost:19006,http://localhost:3000,http://your-frontend-url
   ```

3. **Restart backend** after changing `.env`

### Connection Refused

1. **Check backend is running**:

   ```powershell
   curl http://localhost:8000/ping
   ```

2. **Check firewall** (Windows):

   - Allow port 8000 in Windows Firewall
   - Or temporarily disable firewall for testing

3. **Use correct IP**:
   - Same WiFi network: `http://192.168.1.136:8000`
   - Localhost only: `http://localhost:8000`

### API Key Issues

The `/tools` endpoint requires an API key header:

```javascript
headers: {
  'X-API-Key': 'longsecretapikeyforprivacy8u41j0c8rhfncoiudfncou3hrndcuy2i3hndocuuwoa38ewuj0qocyhbcnadmza'
}
```

All other endpoints work without authentication.

---

## 📱 Mobile Device Testing

### Same Network

1. Ensure mobile device is on same WiFi as your computer
2. Use `http://192.168.1.136:8000` in your app
3. Test with: `curl http://192.168.1.136:8000/ping` from mobile browser

### Different Network / Remote Testing

Use ngrok:

```powershell
ngrok http 8000
# Use the https URL provided (e.g., https://abc123.ngrok.io)
```

---

## ✅ Integration Checklist

- [ ] Backend running on `http://192.168.1.136:8000`
- [ ] Frontend configured with correct API_BASE_URL
- [ ] CORS origins include your frontend URL
- [ ] Test `/ping` endpoint from frontend
- [ ] Test `/reminders` endpoint
- [ ] Test `/chat` endpoint
- [ ] Handle API responses in UI
- [ ] Add error handling for network failures
- [ ] Add loading states
- [ ] Test on physical device (if mobile)

---

## 🚀 Next Steps

1. **Update frontend config** with `http://192.168.1.136:8000`
2. **Test connection** with `/ping` endpoint
3. **Fix bugs** in your frontend as you integrate
4. **Test all features** end-to-end
5. **Deploy backend** to production when ready
6. **Update frontend** to use production URL

---

## 📞 Need Help?

If you encounter issues:

1. Check backend logs: `logs/server.log`
2. Check browser/app console for errors
3. Verify network connectivity
4. Test endpoints with curl/Postman first
5. Check CORS configuration

Your backend is ready and waiting for your frontend! 🎉
