import { createBottomTabNavigator } from "@react-navigation/bottom-tabs";
import { NavigationContainer } from "@react-navigation/native";
import { createNativeStackNavigator } from "@react-navigation/native-stack";
import { useEffect, useContext, useRef } from "react";
import ChatScreen from "./screens/ChatScreen";
import ToDoScreen from "./screens/ToDoScreen";
import RemindersScreen from "./screens/RemindersScreen";
import BrainScreen from "./screens/BrainScreen";
import SettingsScreen from "./screens/SettingsScreen";
import { AppProvider, AppContext } from "./contexts/AppContext";
import { Ionicons } from '@expo/vector-icons';
import { setupNotificationListeners } from "./notifications/NotificationService";
import { useFonts, Outfit_300Light, Outfit_400Regular, Outfit_500Medium, Outfit_600SemiBold, Outfit_700Bold } from '@expo-google-fonts/outfit';
import { Inter_400Regular, Inter_500Medium, Inter_600SemiBold, Inter_700Bold } from '@expo-google-fonts/inter';
import { View, StyleSheet, ActivityIndicator } from 'react-native';
import { BlurView } from 'expo-blur';

const Tab = createBottomTabNavigator();
const Stack = createNativeStackNavigator();

function TabNavigator() {
  return (
    <Tab.Navigator
      screenOptions={ ({ route }) => ({
        tabBarIcon: ({ focused, color, size }) => {
          let iconName;
          if (route.name === 'Home') {
            iconName = focused ? 'home' : 'home-outline';
          } else if (route.name === 'Tasks') {
            iconName = focused ? 'checkmark-circle' : 'checkmark-circle-outline';
          } else if (route.name === 'Reminders') {
            iconName = focused ? 'notifications' : 'notifications-outline';
          } else if (route.name === 'Brain') {
            iconName = focused ? 'hardware-chip' : 'hardware-chip-outline';
          }
          return <Ionicons name={ iconName } size={ 24 } color={ color } />;
        },
        headerShown: false,
        tabBarActiveTintColor: '#2563EB',
        tabBarInactiveTintColor: '#94A3B8',
        tabBarStyle: {
          position: 'absolute',
          borderTopWidth: 0,
          elevation: 0,
          backgroundColor: 'transparent',
          height: 60,
          paddingBottom: 8,
        },
        tabBarBackground: () => (
          <BlurView intensity={ 80 } style={ StyleSheet.absoluteFill } tint="light" />
        ),
        tabBarLabelStyle: {
          fontFamily: 'Inter_500Medium',
          fontSize: 10,
        }
      }) }
    >
      <Tab.Screen name="Home" component={ ChatScreen } />
      <Tab.Screen name="Tasks" component={ ToDoScreen } />
      <Tab.Screen name="Reminders" component={ RemindersScreen } />
      <Tab.Screen name="Brain" component={ BrainScreen } />
    </Tab.Navigator>
  );
}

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
      <Stack.Navigator screenOptions={{ headerShown: false }}>
        <Stack.Screen name="MainTabs" component={ TabNavigator } />
        <Stack.Screen name="Settings" component={ SettingsScreen } options={{ headerShown: false, presentation: 'modal' }} />
      </Stack.Navigator>
    </NavigationContainer>
  );
}

export default function App() {
  let [fontsLoaded] = useFonts({
    Outfit_300Light, Outfit_400Regular, Outfit_500Medium, Outfit_600SemiBold, Outfit_700Bold,
    Inter_400Regular, Inter_500Medium, Inter_600SemiBold, Inter_700Bold,
  });

  if (!fontsLoaded) {
    return (
      <View style={{ flex: 1, justifyContent: 'center', alignItems: 'center' }}>
        <ActivityIndicator size="large" color="#2563EB" />
      </View>
    );
  }

  return (
    <AppProvider>
      <AppNavigator />
    </AppProvider>
  );
}
