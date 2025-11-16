# 🚀 Quick Reference - Backend for Mobile

## 🎯 What's Been Implemented

### ✅ Backend Features

- **`GET /tools`** - Discover available tools programmatically
- **API Key Auth** - Optional security via `X-API-Key` header
- **CORS** - Configured for Expo app origins
- **Docker** - One-command deployment
- **Environment Config** - 12-factor app ready

### ✅ Documentation Created

- `DEPLOYMENT.md` - Deploy to VPS/Docker/Cloud
- `MOBILE_INTEGRATION.md` - Build Expo mobile app
- `BACKEND_SUMMARY.md` - Implementation details
- Updated `README.md` - Quick start guide

---

## 🏃 Quick Commands

### Start Backend (Local Development)

```bash
# Option 1: Direct Python
python server.py

# Option 2: With venv
.\venv\Scripts\Activate.ps1  # Windows
python server.py

# Option 3: Docker (recommended)
docker-compose up -d
```

### Test Backend

```bash
# Health check
curl http://localhost:8000/ping

# Get tools (no auth)
curl http://localhost:8000/tools

# Get tools (with auth)
curl -H "X-API-Key: your-key" http://localhost:8000/tools

# List reminders
curl http://localhost:8000/reminders

# Run integration tests
python test_backend_integration.py
```

### Get Your Local IP (for mobile testing)

```bash
# Windows
ipconfig | findstr IPv4

# Result example: 192.168.1.100
```

---

## 📱 Next Step: Build Mobile App

### 1. Create Expo App

```bash
npx create-expo-app personal-assistant-app
cd personal-assistant-app
```

### 2. Install Dependencies

```bash
npm install @react-navigation/native @react-navigation/stack
npm install axios expo-notifications expo-device
npm install @react-native-async-storage/async-storage
npm install react-native-safe-area-context react-native-screens
```

### 3. Configure API Client

Create `src/config/api.ts`:

```typescript
export const API_BASE_URL = "http://192.168.1.100:8000"; // Your IP
export const API_KEY = ""; // If you set one

import axios from "axios";
const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
    ...(API_KEY && { "X-API-Key": API_KEY }),
  },
});
export default apiClient;
```

### 4. Copy Code from MOBILE_INTEGRATION.md

- `src/services/reminderService.ts` - API calls
- `src/services/notificationService.ts` - Local notifications
- `src/screens/RemindersScreen.tsx` - UI

### 5. Run App

```bash
npx expo start

# Scan QR code with Expo Go app
# Or press 'a' for Android emulator
```

---

## 🐳 Docker Deployment

### Local Testing

```bash
docker-compose up -d
docker-compose logs -f
```

### Production (VPS)

```bash
# 1. SSH to your server
ssh user@your-server.com

# 2. Clone repo
git clone <your-repo>
cd personal-assistant

# 3. Setup environment
cp .env.example .env
nano .env  # Set API_KEY

# 4. Deploy
docker-compose up -d

# 5. Setup nginx + HTTPS
sudo apt install nginx certbot
# Follow DEPLOYMENT.md for nginx config
```

---

## 🔐 Security Setup

### Generate API Key

```bash
# Generate random key
python -c "import secrets; print(secrets.token_urlsafe(32))"

# Or
openssl rand -hex 32
```

### Set API Key

```bash
# Method 1: Environment variable
export API_KEY=your-generated-key

# Method 2: .env file
echo "API_KEY=your-generated-key" > .env

# Method 3: In config.py (not recommended)
API_KEY = "your-generated-key"
```

### Update Expo App

In `src/config/api.ts`:

```typescript
export const API_KEY = "your-generated-key";
```

---

## 📊 Available Endpoints

### Public Endpoints

- `GET /` - Hello message
- `GET /ping` - Health check
- `POST /chat` - Main chat interface
- `POST /voice` - Voice interaction
- `GET /reminders` - List time reminders
- `POST /reminders` - Create time reminder
- `DELETE /reminders/{id}` - Cancel reminder
- `GET /todos` - List todos
- `GET /personality-profile` - Get user profile

### Protected Endpoints (require API key)

- `GET /tools` - Tool registry metadata

---

## 🧪 Testing Checklist

- [ ] Backend starts without errors: `python server.py`
- [ ] Health check works: `curl localhost:8000/ping`
- [ ] Tools endpoint works: `curl localhost:8000/tools`
- [ ] Reminders endpoint works: `curl localhost:8000/reminders`
- [ ] Can create reminder: `curl -X POST localhost:8000/reminders -d '{"task":"test","datetime":"tomorrow"}'`
- [ ] Docker build works: `docker build -t assistant .`
- [ ] Docker compose works: `docker-compose up`
- [ ] Integration tests pass: `python test_backend_integration.py`

---

## 🔧 Troubleshooting

### "Module not found"

```bash
pip install -r requirements.txt
```

### "Port already in use"

```bash
# Windows
netstat -ano | findstr :8000
taskkill /PID <pid> /F
```

### "Can't connect from mobile"

- Check firewall (allow port 8000)
- Verify same WiFi network
- Use `ipconfig` to confirm IP address
- Try: `curl http://YOUR_IP:8000/ping` from another device

### "API key rejected"

- Check header: `X-API-Key: your-key`
- Verify API_KEY in config matches
- Restart server after changing API_KEY

---

## 📚 File Reference

| File                          | Purpose                     |
| ----------------------------- | --------------------------- |
| `server.py`                   | FastAPI server + endpoints  |
| `config.py`                   | Configuration + env vars    |
| `tools.py`                    | Tool implementations        |
| `Dockerfile`                  | Container build config      |
| `docker-compose.yml`          | Docker orchestration        |
| `.env.example`                | Environment template        |
| `DEPLOYMENT.md`               | Deployment guide (detailed) |
| `MOBILE_INTEGRATION.md`       | Mobile app guide (complete) |
| `test_backend_integration.py` | Integration tests           |

---

## 🎓 Learning Path

1. **Test locally** (5 min)

   ```bash
   python server.py
   curl localhost:8000/tools
   ```

2. **Deploy with Docker** (10 min)

   ```bash
   docker-compose up -d
   ```

3. **Build Expo app** (30 min)

   - Follow MOBILE_INTEGRATION.md
   - Test with Expo Go

4. **Create APK** (15 min)

   ```bash
   eas build --platform android
   ```

5. **Share app** (1 min)
   - Download APK from Expo dashboard
   - Share file or upload to Play Store

---

## 📞 Support

- **Backend issues**: See DEPLOYMENT.md troubleshooting
- **Mobile issues**: See MOBILE_INTEGRATION.md troubleshooting
- **Docker issues**: Check `docker-compose logs -f`
- **API questions**: See API_DOCS.md

---

**Status**: ✅ Backend complete and ready for mobile integration!

**Next**: Follow MOBILE_INTEGRATION.md to build your Expo app.
