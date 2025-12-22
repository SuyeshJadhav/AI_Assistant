// notifications/NotificationService.js
import * as Notifications from 'expo-notifications';
import * as Location from 'expo-location';
import * as TaskManager from 'expo-task-manager';

const LOCATION_TASK_NAME = 'background-location-task';

// Configure notification behavior
Notifications.setNotificationHandler({
	handleNotification: async () => ({
		shouldShowAlert: true,
		shouldPlaySound: true,
		shouldSetBadge: true,
	}),
});

export class NotificationService {
	constructor(serverIP) {
		this.serverIP = serverIP;
	}

	// Request notification permissions
	async requestPermissions() {
		const { status: existingStatus } = await Notifications.getPermissionsAsync();
		let finalStatus = existingStatus;

		if (existingStatus !== 'granted') {
			const { status } = await Notifications.requestPermissionsAsync();
			finalStatus = status;
		}

		if (finalStatus !== 'granted') {
			alert('Failed to get push notification permissions!');
			return false;
		}

		return true;
	}

	// Request location permissions for location-based reminders
	async requestLocationPermissions() {
		const { status: foregroundStatus } = await Location.requestForegroundPermissionsAsync();

		if (foregroundStatus !== 'granted') {
			alert('Permission to access location was denied');
			return false;
		}

		const { status: backgroundStatus } = await Location.requestBackgroundPermissionsAsync();

		if (backgroundStatus !== 'granted') {
			alert('Background location permission is needed for location reminders');
			return false;
		}

		return true;
	}

	// Start location-based reminder monitoring
	async startLocationMonitoring() {
		const hasPermissions = await this.requestLocationPermissions();
		if (!hasPermissions) return;

		// Define the background task
		TaskManager.defineTask(LOCATION_TASK_NAME, async ({ data, error }) => {
			if (error) {
				console.error('Location task error:', error);
				return;
			}

			if (data) {
				const { locations } = data;
				const location = locations[0];

				// Check for nearby reminders
				await this.checkLocationReminders(location.coords);
			}
		});

		// Start watching position
		await Location.startLocationUpdatesAsync(LOCATION_TASK_NAME, {
			accuracy: Location.Accuracy.Balanced,
			distanceInterval: 100, // Update every 100 meters
			deferredUpdatesInterval: 300000, // 5 minutes
			foregroundService: {
				notificationTitle: 'Location Reminders Active',
				notificationBody: 'Monitoring for location-based tasks',
			},
		});
	}

	// Stop location monitoring
	async stopLocationMonitoring() {
		await Location.stopLocationUpdatesAsync(LOCATION_TASK_NAME);
	}

	// Check if we're near any location reminders
	async checkLocationReminders(currentLocation) {
		try {
			const response = await fetch(`http://${this.serverIP}:8000/check-location-reminders`, {
				method: 'POST',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify({
					latitude: currentLocation.latitude,
					longitude: currentLocation.longitude,
					radius: 500, // 500 meters
				}),
			});

			const data = await response.json();

			if (data.reminders && data.reminders.length > 0) {
				for (const reminder of data.reminders) {
					await this.sendNotification(
						'📍 Location Reminder',
						reminder.task,
						{ type: 'location_reminder', reminderId: reminder.id }
					);
				}
			}
		} catch (error) {
			console.error('Error checking location reminders:', error);
		}
	}

	// Send a local notification
	async sendNotification(title, body, data = {}) {
		await Notifications.scheduleNotificationAsync({
			content: {
				title,
				body,
				data,
				sound: true,
			},
			trigger: null, // Send immediately
		});
	}

	// Schedule a notification for a specific time
	async scheduleNotification(title, body, triggerDate, data = {}) {
		const identifier = await Notifications.scheduleNotificationAsync({
			content: {
				title,
				body,
				data,
			},
			trigger: { date: triggerDate, type: 'date' },
		});
		return identifier;
	}

	// Fetch and schedule all time-based reminders
	async syncTimeReminders() {
		try {
			const response = await fetch(`http://${this.serverIP}:8000/reminders`);
			const data = await response.json();

			if (data.reminders && data.reminders.length > 0) {
				// Cancel all existing scheduled notifications
				await Notifications.cancelAllScheduledNotificationsAsync();

				// Schedule new notifications for each reminder
				for (const reminder of data.reminders) {
					const triggerDate = new Date(reminder.remind_at);

					// Only schedule if the reminder is in the future
					if (triggerDate > new Date()) {
						await this.scheduleNotification(
							'⏰ Reminder',
							reminder.title,
							triggerDate,
							{
								type: 'time_reminder',
								reminderId: reminder.id,
								title: reminder.title
							}
						);
						console.log(`Scheduled reminder: ${reminder.title} at ${triggerDate}`);
					}
				}

				console.log(`Synced ${data.reminders.length} time-based reminders`);
				return data.reminders.length;
			}

			// No reminders found
			return 0;
		} catch (error) {
			console.error('Error syncing time reminders:', error);
			return 0;
		}
	}

	// Mark reminder as completed on the server
	async markReminderComplete(reminderId) {
		try {
			const response = await fetch(
				`http://${this.serverIP}:8000/reminders/${reminderId}/complete`,
				{ method: 'PATCH' }
			);
			const data = await response.json();
			console.log('Reminder marked as complete:', data.message);
		} catch (error) {
			console.error('Error marking reminder complete:', error);
		}
	}

	// Check for overdue todos and notify
	async checkOverdueTodos() {
		try {
			const response = await fetch(`http://${this.serverIP}:8000/check-overdue-todos`);
			const data = await response.json();

			if (data.overdue && data.overdue.length > 0) {
				await this.sendNotification(
					'⏰ Overdue Tasks',
					`You have ${data.overdue.length} overdue task(s)`,
					{ type: 'overdue_todos', count: data.overdue.length }
				);
			}
		} catch (error) {
			console.error('Error checking overdue todos:', error);
		}
	}

	// Daily summary notification
	async sendDailySummary() {
		try {
			const response = await fetch(`http://${this.serverIP}:8000/daily-summary`);
			const data = await response.json();

			if (data.summary) {
				await this.sendNotification(
					'🌅 Daily Summary',
					data.summary,
					{ type: 'daily_summary' }
				);
			}
		} catch (error) {
			console.error('Error getting daily summary:', error);
		}
	}
}

// Setup notification listeners
export function setupNotificationListeners(navigation, serverIP) {
	const notificationService = new NotificationService(serverIP);

	// Handle notification tapped when app is in foreground
	const foregroundSubscription = Notifications.addNotificationReceivedListener(notification => {
		console.log('Notification received in foreground:', notification);

		// Mark time reminder as complete when notification is shown
		const data = notification.request.content.data;
		if (data.type === 'time_reminder' && data.reminderId) {
			notificationService.markReminderComplete(data.reminderId);
		}
	});

	// Handle notification tapped when app is in background
	const responseSubscription = Notifications.addNotificationResponseReceivedListener(response => {
		const data = response.notification.request.content.data;

		// Navigate based on notification type
		if (data.type === 'overdue_todos' || data.type === 'location_reminder') {
			navigation.navigate('To-Dos');
		} else if (data.type === 'time_reminder') {
			navigation.navigate('Reminders');

			// Mark as complete
			if (data.reminderId) {
				notificationService.markReminderComplete(data.reminderId);
			}
		}
	});

	return () => {
		foregroundSubscription.remove();
		responseSubscription.remove();
	};
}