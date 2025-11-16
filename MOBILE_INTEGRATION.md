# Mobile App Integration Guide

This guide explains how to integrate the Personal AI Assistant backend with a React Native (Expo) mobile app.

## Architecture Overview

```
┌─────────────────┐         HTTPS/REST         ┌──────────────────┐
│                 │ ◄─────────────────────────►│                  │
│  Expo Mobile    │   API calls + responses    │  FastAPI Backend │
│  App (React     │                            │  (Python)        │
│  Native)        │                            │                  │
│                 │                            │  - LLM/Agent     │
│  - UI/UX        │                            │  - Database      │
│  - Local        │                            │  - Tools         │
│    Notifications│                            │  - Memory        │
│                 │                            │                  │
└─────────────────┘                            └──────────────────┘
      │
      │ Local scheduling
      ▼
┌─────────────────┐
│ Device OS       │
│ Notification    │
│ System          │
└─────────────────┘
```

## Backend Setup

See [DEPLOYMENT.md](DEPLOYMENT.md) for complete deployment instructions.

### Quick Start (Development)

1. **Start backend locally**

   ```bash
   # Activate virtual environment
   .\venv\Scripts\Activate.ps1  # Windows
   source venv/bin/activate      # Mac/Linux

   # Start server
   python server.py
   ```

2. **Get your local IP address**

   ```bash
   ipconfig  # Windows - look for IPv4 Address
   ifconfig  # Mac/Linux - look for inet
   ```

   Example: `192.168.1.100`

3. **Test the API**
   ```bash
   curl http://localhost:8000/ping
   curl http://localhost:8000/reminders
   ```

### Production (Docker)

```bash
# Build and run
docker-compose up -d

# Or deploy to cloud (see DEPLOYMENT.md)
```

## Expo App Setup

### 1. Create Expo App

```bash
npx create-expo-app personal-assistant-app
cd personal-assistant-app
```

### 2. Install Dependencies

```bash
# Core dependencies
npm install @react-navigation/native @react-navigation/stack
npm install axios
npm install expo-notifications expo-device

# Additional helpers
npm install @react-native-async-storage/async-storage
npm install react-native-safe-area-context react-native-screens
```

### 3. Configure API Client

Create `src/config/api.ts`:

```typescript
import Constants from "expo-constants";

// Development: use your local machine's IP
// Production: use your deployed backend URL
export const API_BASE_URL = __DEV__
  ? "http://192.168.1.100:8000" // Replace with YOUR local IP
  : "https://your-production-url.com";

export const API_KEY = "your-api-key-here"; // Set if backend requires it

// API Client
import axios from "axios";

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
  headers: {
    "Content-Type": "application/json",
    ...(API_KEY && { "X-API-Key": API_KEY }),
  },
});

export default apiClient;
```

### 4. Implement API Functions

Create `src/services/reminderService.ts`:

```typescript
import apiClient from "../config/api";

export interface TimeReminder {
  id: number;
  task: string;
  remind_at: string;
  created_at: string;
  status: string;
}

export const reminderService = {
  // Get all reminders
  async getReminders(): Promise<TimeReminder[]> {
    const response = await apiClient.get("/reminders");
    return response.data.reminders;
  },

  // Create a new reminder
  async createReminder(task: string, datetime: string): Promise<string> {
    const response = await apiClient.post("/reminders", {
      task,
      datetime,
    });
    return response.data.message;
  },

  // Cancel a reminder
  async cancelReminder(reminderId: number): Promise<string> {
    const response = await apiClient.delete(`/reminders/${reminderId}`);
    return response.data.message;
  },

  // Mark reminder as completed
  async completeReminder(reminderId: number): Promise<string> {
    const response = await apiClient.patch(`/reminders/${reminderId}/complete`);
    return response.data.message;
  },
};
```

### 5. Setup Notifications

Create `src/services/notificationService.ts`:

```typescript
import * as Notifications from "expo-notifications";
import * as Device from "expo-device";
import { Platform } from "react-native";

// Configure notification handler
Notifications.setNotificationHandler({
  handleNotification: async () => ({
    shouldShowAlert: true,
    shouldPlaySound: true,
    shouldSetBadge: true,
  }),
});

export const notificationService = {
  // Request permissions
  async requestPermissions() {
    if (!Device.isDevice) {
      alert("Notifications only work on physical devices");
      return false;
    }

    const { status: existingStatus } =
      await Notifications.getPermissionsAsync();
    let finalStatus = existingStatus;

    if (existingStatus !== "granted") {
      const { status } = await Notifications.requestPermissionsAsync();
      finalStatus = status;
    }

    if (finalStatus !== "granted") {
      alert("Failed to get notification permissions");
      return false;
    }

    // Android: create notification channel
    if (Platform.OS === "android") {
      await Notifications.setNotificationChannelAsync("reminders", {
        name: "Reminders",
        importance: Notifications.AndroidImportance.MAX,
        vibrationPattern: [0, 250, 250, 250],
        lightColor: "#FF231F7C",
      });
    }

    return true;
  },

  // Schedule a local notification
  async scheduleNotification(task: string, datetime: Date, reminderId: number) {
    const trigger = {
      date: datetime,
      channelId: "reminders",
    };

    const notificationId = await Notifications.scheduleNotificationAsync({
      content: {
        title: "🔔 Reminder",
        body: task,
        data: { reminderId },
        sound: true,
        priority: Notifications.AndroidNotificationPriority.HIGH,
      },
      trigger,
    });

    return notificationId;
  },

  // Cancel a scheduled notification
  async cancelNotification(notificationId: string) {
    await Notifications.cancelScheduledNotificationAsync(notificationId);
  },

  // Get all scheduled notifications
  async getAllScheduledNotifications() {
    return await Notifications.getAllScheduledNotificationsAsync();
  },
};
```

### 6. Create Reminder Screen

Create `src/screens/RemindersScreen.tsx`:

```typescript
import React, { useState, useEffect } from "react";
import {
  View,
  Text,
  FlatList,
  Button,
  TextInput,
  StyleSheet,
  Alert,
} from "react-native";
import { reminderService, TimeReminder } from "../services/reminderService";
import { notificationService } from "../services/notificationService";

export default function RemindersScreen() {
  const [reminders, setReminders] = useState<TimeReminder[]>([]);
  const [task, setTask] = useState("");
  const [datetime, setDatetime] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    loadReminders();
    notificationService.requestPermissions();
  }, []);

  const loadReminders = async () => {
    try {
      const data = await reminderService.getReminders();
      setReminders(data);
    } catch (error) {
      Alert.alert("Error", "Failed to load reminders");
      console.error(error);
    }
  };

  const handleAddReminder = async () => {
    if (!task || !datetime) {
      Alert.alert("Error", "Please enter both task and datetime");
      return;
    }

    setLoading(true);
    try {
      // Add to backend
      const message = await reminderService.createReminder(task, datetime);

      // Schedule local notification
      const reminderDate = new Date(datetime);
      await notificationService.scheduleNotification(task, reminderDate, 0);

      Alert.alert("Success", message);
      setTask("");
      setDatetime("");
      loadReminders();
    } catch (error) {
      Alert.alert("Error", "Failed to create reminder");
      console.error(error);
    } finally {
      setLoading(false);
    }
  };

  const handleCancelReminder = async (reminderId: number) => {
    try {
      await reminderService.cancelReminder(reminderId);
      Alert.alert("Success", "Reminder cancelled");
      loadReminders();
    } catch (error) {
      Alert.alert("Error", "Failed to cancel reminder");
    }
  };

  return (
    <View style={styles.container}>
      <Text style={styles.title}>Reminders</Text>

      <View style={styles.form}>
        <TextInput
          style={styles.input}
          placeholder="Task"
          value={task}
          onChangeText={setTask}
        />
        <TextInput
          style={styles.input}
          placeholder="Datetime (e.g., 'tomorrow at 3pm')"
          value={datetime}
          onChangeText={setDatetime}
        />
        <Button
          title={loading ? "Adding..." : "Add Reminder"}
          onPress={handleAddReminder}
          disabled={loading}
        />
      </View>

      <FlatList
        data={reminders}
        keyExtractor={(item) => item.id.toString()}
        renderItem={({ item }) => (
          <View style={styles.reminderItem}>
            <Text style={styles.reminderTask}>{item.task}</Text>
            <Text style={styles.reminderDate}>
              {new Date(item.remind_at).toLocaleString()}
            </Text>
            <Button
              title="Cancel"
              color="red"
              onPress={() => handleCancelReminder(item.id)}
            />
          </View>
        )}
        refreshing={loading}
        onRefresh={loadReminders}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    padding: 20,
    backgroundColor: "#fff",
  },
  title: {
    fontSize: 24,
    fontWeight: "bold",
    marginBottom: 20,
  },
  form: {
    marginBottom: 20,
  },
  input: {
    borderWidth: 1,
    borderColor: "#ddd",
    padding: 10,
    marginBottom: 10,
    borderRadius: 5,
  },
  reminderItem: {
    padding: 15,
    borderWidth: 1,
    borderColor: "#ddd",
    borderRadius: 5,
    marginBottom: 10,
  },
  reminderTask: {
    fontSize: 16,
    fontWeight: "bold",
  },
  reminderDate: {
    color: "#666",
    marginTop: 5,
    marginBottom: 10,
  },
});
```

### 7. Update App.tsx

```typescript
import React from "react";
import { NavigationContainer } from "@react-navigation/native";
import { createStackNavigator } from "@react-navigation/stack";
import RemindersScreen from "./src/screens/RemindersScreen";

const Stack = createStackNavigator();

export default function App() {
  return (
    <NavigationContainer>
      <Stack.Navigator>
        <Stack.Screen
          name="Reminders"
          component={RemindersScreen}
          options={{ title: "Personal Assistant" }}
        />
      </Stack.Navigator>
    </NavigationContainer>
  );
}
```

## Running the App

### Development Mode

1. **Start backend**

   ```bash
   python server.py
   ```

2. **Start Expo dev server**

   ```bash
   npm start
   # or
   npx expo start
   ```

3. **Run on device/simulator**
   - Press `a` for Android
   - Press `i` for iOS
   - Scan QR code with Expo Go app

## Building for Distribution

### Android APK (Sideloading)

1. **Install EAS CLI**

   ```bash
   npm install -g eas-cli
   eas login
   ```

2. **Configure build**

   ```bash
   eas build:configure
   ```

3. **Build APK**

   ```bash
   eas build --platform android --profile preview
   ```

4. **Download and share**
   - APK will be available in your Expo dashboard
   - Users can sideload by enabling "Install from Unknown Sources"

### Production Build (Google Play / App Store)

See [EAS Build Documentation](https://docs.expo.dev/build/introduction/)

```bash
# Android
eas build --platform android --profile production

# iOS (requires Apple Developer account)
eas build --platform ios --profile production

# Submit to stores
eas submit --platform android
eas submit --platform ios
```

## Privacy & Security

### Data Privacy

- **Local-first**: All reminders stored on backend you control
- **No third-party**: No data sent to external services
- **Self-hosted**: Deploy backend on your own infrastructure

### Security Best Practices

1. **Use HTTPS** in production (ngrok for testing, Let's Encrypt for production)
2. **Set API_KEY** in backend config and include in app requests
3. **Validate inputs** on both frontend and backend
4. **Rate limiting** - add to backend if exposing publicly

## Troubleshooting

### "Network request failed"

- Check backend is running: `curl http://192.168.1.XXX:8000/ping`
- Verify IP address in `api.ts` matches your machine
- Both devices must be on same WiFi network
- Check firewall isn't blocking port 8000

### Notifications not showing

- Ensure physical device (not simulator for production)
- Check notification permissions granted
- Verify notification channel setup (Android)
- Test with `expo-notifications` test notification

### iOS "App Transport Security"

- iOS requires HTTPS for network requests
- For development, use ngrok: `ngrok http 8000`
- Update API_BASE_URL to use ngrok HTTPS URL

### Build errors

- Clear cache: `npx expo start -c`
- Reinstall dependencies: `rm -rf node_modules && npm install`
- Check EAS build logs for specific errors

## Next Steps

1. **Add more screens**: Chat interface, profile management, settings
2. **Implement chat**: Use `/chat` endpoint for conversational AI
3. **Add authentication**: User accounts and multi-user support
4. **Background sync**: Periodic refresh of reminders
5. **Offline mode**: Cache data and sync when online
6. **Push notifications**: Use Expo Push for server-triggered alerts

## Resources

- [Expo Documentation](https://docs.expo.dev/)
- [Expo Notifications](https://docs.expo.dev/versions/latest/sdk/notifications/)
- [React Navigation](https://reactnavigation.org/)
- [Backend API Documentation](API_DOCS.md)
- [Deployment Guide](DEPLOYMENT.md)
