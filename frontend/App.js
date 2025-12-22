import { createBottomTabNavigator } from "@react-navigation/bottom-tabs";
import { NavigationContainer } from "@react-navigation/native";
import { useEffect, useContext, useRef } from "react";
import ChatScreen from "./screens/ChatScreen";
import ToDoScreen from "./screens/ToDoScreen";
import RemindersScreen from "./screens/RemindersScreen";
import SettingsScreen from "./screens/SettingsScreen";
import { AppProvider, AppContext } from "./contexts/AppContext";
import { Ionicons } from '@expo/vector-icons';
import { setupNotificationListeners } from "./notifications/NotificationService";

const Tab = createBottomTabNavigator();

function AppNavigator() {
  const { serverIP } = useContext(AppContext);
  const navigationRef = useRef();

  useEffect(() => {
    if (serverIP && navigationRef.current) {
      const cleanup = setupNotificationListeners(navigationRef.current, serverIP);
      return cleanup;
    }
  }, [serverIP]);

  return (
    <NavigationContainer ref={ navigationRef }>
      <Tab.Navigator
        screenOptions={ ({ route }) => ({
          // This function runs for each tab
          tabBarIcon: ({ focused, color, size }) => {
            let iconName;

            if (route.name === 'Chat') {
              iconName = focused ? 'chatbubbles' : 'chatbubbles-outline';
            } else if (route.name === 'To-Dos') {
              iconName = focused ? 'list-circle' : 'list-circle-outline';
            } else if (route.name === 'Reminders') {
              iconName = focused ? 'alarm' : 'alarm-outline';
            } else if (route.name === 'Settings') {
              iconName = focused ? 'settings' : 'settings-outline';
            }

            // Return the icon component
            return <Ionicons name={ iconName } size={ size } color={ color } />;
          },
          headerShown: false,
          tabBarActiveTintColor: '#007AFF',
          tabBarInactiveTintColor: 'gray',
        }) }
      >
        <Tab.Screen name="Chat" component={ ChatScreen } />
        <Tab.Screen name="To-Dos" component={ ToDoScreen } />
        <Tab.Screen name="Reminders" component={ RemindersScreen } />
        <Tab.Screen name="Settings" component={ SettingsScreen } />
      </Tab.Navigator>
    </NavigationContainer>
  );
}

export default function App() {
  return (
    <AppProvider>
      <AppNavigator />
    </AppProvider>
  );
}
