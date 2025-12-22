// contexts/AppContext.js
import AsyncStorage from "@react-native-async-storage/async-storage";
import { useEffect, useState, useRef } from "react";
import React from "react";
import { AppState } from "react-native";
import { NotificationService } from "../notifications/NotificationService";

export const AppContext = React.createContext();

export const AppProvider = ({ children }) => {
	const [serverIP, setServerIP] = useState(process.env.EXPO_PUBLIC_SERVER_IP);
	const [serverStatus, setServerStatus] = useState('unknown');
	const [homeLocation, setHomeLocation] = useState('');
	const [notificationsEnabled, setNotificationsEnabled] = useState(false);
	const [locationRemindersEnabled, setLocationRemindersEnabled] = useState(false);
	const [dailySummaryTime, setDailySummaryTime] = useState('08:00'); // 8 AM default

	const notificationService = useRef(null);
	const appState = useRef(AppState.currentState);
	const backgroundCheckInterval = useRef(null);

	const checkServerStatus = async (ip) => {
		if (!ip) {
			setServerStatus('offline');
			return;
		}
		setServerStatus('checking');
		const controller = new AbortController();
		const timeoutId = setTimeout(() => controller.abort(), 10000);
		try {
			const response = await fetch(`http://${ip}:8000/ping`, {
				method: 'GET',
				signal: controller.signal
			});
			if (response.status === 200) {
				setServerStatus('online');
				return true;
			} else {
				setServerStatus('offline');
				return false;
			}
		} catch (error) {
			if (error.name === 'AbortError') {
				console.error('Ping failed due to timeout!');
			} else {
				console.error('Ping failed!', error);
			}
			setServerStatus('offline');
			return false;
		} finally {
			clearTimeout(timeoutId);
		}
	};

	// Initialize notification service
	useEffect(() => {
		if (serverIP) {
			notificationService.current = new NotificationService(serverIP);
			loadNotificationSettings();
		}
	}, [serverIP]);

	// Load all settings from storage
	useEffect(() => {
		const loadData = async () => {
			try {
				const [ip, location, notifEnabled, locationEnabled, summaryTime] = await Promise.all([
					AsyncStorage.getItem('serverIP'),
					AsyncStorage.getItem('homeLocation'),
					AsyncStorage.getItem('notificationsEnabled'),
					AsyncStorage.getItem('locationRemindersEnabled'),
					AsyncStorage.getItem('dailySummaryTime'),
				]);

				setServerIP(ip || process.env.EXPO_PUBLIC_SERVER_IP || '');
				setHomeLocation(location || '');
				setNotificationsEnabled(notifEnabled === 'true');
				setLocationRemindersEnabled(locationEnabled === 'true');
				setDailySummaryTime(summaryTime || '08:00');

				if (ip) {
					await checkServerStatus(ip);
				}
			} catch (error) {
				console.error('Error loading settings:', error);
			}
		};
		loadData();
	}, []);

	// Load notification settings
	const loadNotificationSettings = async () => {
		try {
			const [notifEnabled, locationEnabled] = await Promise.all([
				AsyncStorage.getItem('notificationsEnabled'),
				AsyncStorage.getItem('locationRemindersEnabled'),
			]);

			if (notifEnabled === 'true') {
				await enableNotifications();
			}
			if (locationEnabled === 'true') {
				await enableLocationReminders();
			}
		} catch (error) {
			console.error('Error loading notification settings:', error);
		}
	};

	// Enable push notifications
	const enableNotifications = async () => {
		if (!notificationService.current) return false;

		const granted = await notificationService.current.requestPermissions();
		if (granted) {
			setNotificationsEnabled(true);
			await AsyncStorage.setItem('notificationsEnabled', 'true');

			// Start periodic checks for overdue todos
			startBackgroundChecks();

			return true;
		}
		return false;
	};

	// Disable push notifications
	const disableNotifications = async () => {
		setNotificationsEnabled(false);
		await AsyncStorage.setItem('notificationsEnabled', 'false');
		stopBackgroundChecks();
	};

	// Enable location-based reminders
	const enableLocationReminders = async () => {
		if (!notificationService.current) return false;

		const granted = await notificationService.current.requestLocationPermissions();
		if (granted) {
			await notificationService.current.startLocationMonitoring();
			setLocationRemindersEnabled(true);
			await AsyncStorage.setItem('locationRemindersEnabled', 'true');
			return true;
		}
		return false;
	};

	// Disable location-based reminders
	const disableLocationReminders = async () => {
		if (notificationService.current) {
			await notificationService.current.stopLocationMonitoring();
		}
		setLocationRemindersEnabled(false);
		await AsyncStorage.setItem('locationRemindersEnabled', 'false');
	};

	// Start background checks for overdue todos
	const startBackgroundChecks = () => {
		// Check every 30 minutes when app is active
		backgroundCheckInterval.current = setInterval(async () => {
			if (notificationsEnabled && notificationService.current) {
				await notificationService.current.checkOverdueTodos();
			}
		}, 30 * 60 * 1000); // 30 minutes

		// Also schedule daily summary
		scheduleDailySummary();
	};

	// Stop background checks
	const stopBackgroundChecks = () => {
		if (backgroundCheckInterval.current) {
			clearInterval(backgroundCheckInterval.current);
			backgroundCheckInterval.current = null;
		}
	};

	// Schedule daily summary notification
	const scheduleDailySummary = async () => {
		if (!notificationService.current || !dailySummaryTime) return;

		const [hours, minutes] = dailySummaryTime.split(':').map(Number);
		const now = new Date();
		const scheduledTime = new Date();
		scheduledTime.setHours(hours, minutes, 0, 0);

		// If time has passed today, schedule for tomorrow
		if (scheduledTime < now) {
			scheduledTime.setDate(scheduledTime.getDate() + 1);
		}

		await notificationService.current.scheduleNotification(
			'🌅 Daily Summary',
			'Tap to see your daily summary',
			scheduledTime,
			{ type: 'daily_summary' }
		);
	};

	// Update daily summary time
	const updateDailySummaryTime = async (time) => {
		setDailySummaryTime(time);
		await AsyncStorage.setItem('dailySummaryTime', time);
		if (notificationsEnabled) {
			await scheduleDailySummary();
		}
	};

	// Handle app state changes
	useEffect(() => {
		const subscription = AppState.addEventListener('change', nextAppState => {
			if (
				appState.current.match(/inactive|background/) &&
				nextAppState === 'active'
			) {
				// App has come to foreground
				console.log('App has come to foreground');

				// Check server status
				if (serverIP) {
					checkServerStatus(serverIP);
				}

				// Check for overdue todos
				if (notificationsEnabled && notificationService.current) {
					notificationService.current.checkOverdueTodos();
				}
			}

			appState.current = nextAppState;
		});

		return () => {
			subscription.remove();
		};
	}, [serverIP, notificationsEnabled]);

	// Cleanup on unmount
	useEffect(() => {
		return () => {
			stopBackgroundChecks();
		};
	}, []);

	const saveServerIP = async (ip) => {
		await AsyncStorage.setItem('serverIP', ip);
		setServerIP(ip);
		await checkServerStatus(ip);

		// Reinitialize notification service with new IP
		if (notificationService.current) {
			notificationService.current = new NotificationService(ip);
		}
	};

	const saveHomeLocation = async (location) => {
		await AsyncStorage.setItem('homeLocation', location);
		setHomeLocation(location);
	};

	// Get stats for display
	const getAssistantStats = async () => {
		if (!serverIP) return null;

		try {
			const response = await fetch(`http://${serverIP}:8000/stats`);
			if (response.ok) {
				return await response.json();
			}
		} catch (error) {
			console.error('Error fetching stats:', error);
		}
		return null;
	};

	return (
		<AppContext.Provider value={ {
			serverIP,
			saveServerIP,
			serverStatus,
			checkServerStatus,
			homeLocation,
			saveHomeLocation,
			notificationsEnabled,
			enableNotifications,
			disableNotifications,
			locationRemindersEnabled,
			enableLocationReminders,
			disableLocationReminders,
			dailySummaryTime,
			updateDailySummaryTime,
			notificationService: notificationService.current,
			getAssistantStats,
		} }>
			{ children }
		</AppContext.Provider>
	);
};