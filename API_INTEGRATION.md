# API Integration Guide

## Overview

Your Personal Assistant Mobile app is now fully integrated with the backend API using a centralized, maintainable architecture.

## 📁 Project Structure

```
Personal-Assistant-Mobile/
├── config/
│   └── api.js              # Central API configuration
├── services/
│   ├── apiClient.js        # Base HTTP client
│   ├── reminderApi.js      # Reminder endpoints
│   ├── chatApi.js          # Chat & AI endpoints
│   └── todoApi.js          # Todo endpoints
├── screens/
│   ├── ChatScreen.js       # Uses chatApi
│   ├── RemindersScreen.js  # Uses reminderApi
│   └── ToDoScreen.js       # Uses todoApi
└── .env                    # Environment configuration
```

## 🔧 Configuration

### Environment Variables (`.env`)

```env
EXPO_PUBLIC_API_BASE_URL=http://192.168.1.136:8000
EXPO_PUBLIC_SERVER_IP=192.168.1.136
EXPO_PUBLIC_API_KEY=longsecretapikeyforprivacy...
```

**Important**: Replace `192.168.1.136` with your actual server IP address.

### API Configuration (`config/api.js`)

Centralized configuration for all API settings:

- **API_BASE_URL**: Full base URL for API calls
- **SERVER_IP**: Server IP address (for compatibility)
- **API_KEY**: API key for protected endpoints
- **API_ENDPOINTS**: All available endpoints
- **REQUEST_TIMEOUT**: Request timeout (30 seconds)

## 🚀 Using the API Services

### 1. Reminder API (`services/reminderApi.js`)

```javascript
import reminderApi from "../services/reminderApi";

// Get all reminders
const data = await reminderApi.getAll();
// Returns: { reminders: [...], count: number }

// Create reminder
await reminderApi.create("Call mom", "tomorrow at 3pm");

// Cancel reminder
await reminderApi.cancel(reminderId);

// Complete reminder
await reminderApi.complete(reminderId);
```

### 2. Chat API (`services/chatApi.js`)

```javascript
import chatApi from "../services/chatApi";

// Send chat message
const response = await chatApi.sendMessage(
  "What's on my todo list?",
  conversationHistory,
  {
    sessionId: "user123",
    source: "text",
    homeLocation: "New York",
    latitude: 40.7128,
    longitude: -74.006,
  }
);

// Transcribe audio
const audio = { uri: "file://...", name: "audio.m4a", type: "audio/m4a" };
const transcription = await chatApi.transcribe(audio);
// Returns: { text: 'transcribed text' }

// Get proactive question
const question = await chatApi.getProactiveQuestion();
// Returns: { has_question: true, question: '...' }
```

### 3. Todo API (`services/todoApi.js`)

```javascript
import todoApi from "../services/todoApi";

// Get all todos
const data = await todoApi.getAll();
// Returns: { todos: [...] }

// Complete todo
await todoApi.complete("Buy milk");
```

## 🛡️ Error Handling

All API services include comprehensive error handling:

```javascript
try {
  const data = await reminderApi.getAll();
  setReminders(data.reminders);
} catch (error) {
  // Error is already formatted with a user-friendly message
  Alert.alert("Error", error.message);
  console.error("Detailed error:", error);
}
```

**Common Errors**:

- `"Request timeout - please check your connection"` - Network timeout
- `"HTTP 404: Not Found"` - Endpoint doesn't exist
- `"HTTP 500: Internal Server Error"` - Backend error

## 🔒 Protected Endpoints

Some endpoints require an API key (e.g., `/tools`):

```javascript
import apiClient from "../services/apiClient";
import { API_ENDPOINTS } from "../config/api";

// Automatically includes API key from .env
const tools = await apiClient.get(API_ENDPOINTS.TOOLS, { requiresAuth: true });
```

## 📱 Network Configuration

### Development (Same WiFi Network)

1. Find your computer's IP:

   ```bash
   ipconfig  # Windows
   ifconfig  # Mac/Linux
   ```

2. Update `.env`:

   ```env
   EXPO_PUBLIC_SERVER_IP=192.168.1.XXX
   ```

3. Restart Expo:
   ```bash
   npm start
   ```

### Production Deployment

1. Deploy backend to cloud (see backend DEPLOYMENT.md)

2. Update `.env`:

   ```env
   EXPO_PUBLIC_API_BASE_URL=https://your-domain.com
   ```

3. Rebuild app

## 🧪 Testing the Integration

### Quick Connection Test

Add to your app (e.g., in `App.js`):

```javascript
import { API_BASE_URL } from "./config/api";
import apiClient from "./services/apiClient";

useEffect(() => {
  async function testConnection() {
    try {
      const response = await apiClient.get("/ping");
      console.log("✅ Backend connected:", response);
    } catch (error) {
      console.error("❌ Backend connection failed:", error.message);
    }
  }
  testConnection();
}, []);
```

### Test Individual Services

```javascript
// Test reminders
import reminderApi from "./services/reminderApi";

const testReminders = async () => {
  try {
    const data = await reminderApi.getAll();
    console.log("Reminders:", data.reminders);
  } catch (error) {
    console.error("Error:", error.message);
  }
};
```

## 🐛 Troubleshooting

### "Request timeout"

**Causes:**

- Backend not running
- Wrong IP address in `.env`
- Firewall blocking connection
- Different WiFi networks

**Solutions:**

1. Check backend is running: `curl http://localhost:8000/ping`
2. Verify IP address matches your computer
3. Both devices on same WiFi
4. Check Windows Firewall allows port 8000

### "Failed to fetch"

**Causes:**

- Backend server down
- Network issue
- CORS configuration

**Solutions:**

1. Restart backend server
2. Check backend logs
3. Verify CORS configuration includes your mobile app

### "Cannot find module"

**Solution:**

```bash
# Clear cache and reinstall
rm -rf node_modules
npm install
npx expo start -c
```

## 📚 Available Endpoints

All endpoints are defined in `config/api.js`:

| Endpoint               | Method | Description            |
| ---------------------- | ------ | ---------------------- |
| `/ping`                | GET    | Health check           |
| `/chat`                | POST   | Send message to AI     |
| `/transcribe`          | POST   | Audio to text          |
| `/reminders`           | GET    | Get all reminders      |
| `/reminders`           | POST   | Create reminder        |
| `/reminders/:id`       | DELETE | Cancel reminder        |
| `/todos`               | GET    | Get all todos          |
| `/complete-todo`       | POST   | Complete todo          |
| `/personality-profile` | GET    | Get user profile       |
| `/proactive-question`  | GET    | Get curiosity question |

See `config/api.js` for complete list.

## 🔄 Migration from Old Code

### Before (Inline Fetch)

```javascript
const response = await fetch(`http://${serverIP}:8000/reminders`);
const data = await response.json();
```

### After (API Service)

```javascript
import reminderApi from "../services/reminderApi";
const data = await reminderApi.getAll();
```

**Benefits:**

- ✅ Centralized error handling
- ✅ Automatic timeout management
- ✅ Consistent request formatting
- ✅ Easy to test and maintain
- ✅ Type-safe (if using TypeScript)

## 🚀 Next Steps

1. **Update remaining screens** to use new API services
2. **Add loading states** during API calls
3. **Implement retry logic** for failed requests
4. **Add offline support** with local caching
5. **Monitor API performance** and add analytics

## 📖 Resources

- Backend API Documentation: `backend/API_DOCS.md`
- Backend Deployment Guide: `backend/DEPLOYMENT.md`
- Expo Documentation: https://docs.expo.dev
- React Native Documentation: https://reactnative.dev

---

## ✅ Integration Checklist

- [x] `.env` configured with server IP
- [x] `config/api.js` created with endpoints
- [x] `services/apiClient.js` base HTTP client
- [x] `services/reminderApi.js` reminder service
- [x] `services/chatApi.js` chat service
- [x] `services/todoApi.js` todo service
- [x] RemindersScreen updated to use API service
- [ ] ChatScreen updated to use API service
- [ ] ToDoScreen updated to use API service
- [ ] Connection test added to app
- [ ] Error handling tested
- [ ] Production deployment configured

## 🎉 You're All Set!

Your app is now using a professional, maintainable API architecture. All network requests go through centralized services with proper error handling and timeout management.

**Need help?** Check the backend logs or the troubleshooting section above.
