// screens/RemindersScreen.js
import { useEffect, useState, useContext } from 'react';
import {
	View, Text, StyleSheet, FlatList, TouchableOpacity,
	RefreshControl, Alert, ActivityIndicator
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import { AppContext } from '../contexts/AppContext';
import reminderApi from '../services/reminderApi';

export default function RemindersScreen() {
	const { serverIP } = useContext(AppContext);
	const [reminders, setReminders] = useState([]);
	const [loading, setLoading] = useState(true);
	const [refreshing, setRefreshing] = useState(false);

	useEffect(() => {
		if (serverIP) {
			fetchReminders();
		}
	}, [serverIP]);

	const fetchReminders = async () => {
		try {
			if (!serverIP) {
				Alert.alert('Error', 'Please set server IP in Settings');
				setLoading(false);
				return;
			}

			const data = await reminderApi.getAll();
			setReminders(data.reminders || []);
		} catch (error) {
			console.error('Error fetching reminders:', error);
			Alert.alert('Error', error.message || 'Failed to fetch reminders');
		} finally {
			setLoading(false);
			setRefreshing(false);
		}
	};

	const onRefresh = () => {
		setRefreshing(true);
		fetchReminders();
	};

	const cancelReminder = async (reminderId, title) => {
		Alert.alert(
			'Cancel Reminder',
			`Are you sure you want to cancel "${title}"?`,
			[
				{ text: 'No', style: 'cancel' },
				{
					text: 'Yes',
					style: 'destructive',
					onPress: async () => {
						try {
							const data = await reminderApi.cancel(reminderId);

							if (data.status === 'success') {
								Alert.alert('Success', data.message);
								fetchReminders();
							}
						} catch (error) {
							console.error('Error canceling reminder:', error);
							Alert.alert('Error', error.message || 'Failed to cancel reminder');
						}
					},
				},
			]
		);
	};

	const formatDateTime = (dateTimeStr) => {
		const date = new Date(dateTimeStr);
		const now = new Date();

		// Check if it's today
		const isToday = date.toDateString() === now.toDateString();

		// Check if it's tomorrow
		const tomorrow = new Date(now);
		tomorrow.setDate(tomorrow.getDate() + 1);
		const isTomorrow = date.toDateString() === tomorrow.toDateString();

		const timeStr = date.toLocaleTimeString('en-US', {
			hour: 'numeric',
			minute: '2-digit',
			hour12: true,
		});

		if (isToday) {
			return `Today at ${timeStr}`;
		} else if (isTomorrow) {
			return `Tomorrow at ${timeStr}`;
		} else {
			return date.toLocaleDateString('en-US', {
				weekday: 'short',
				month: 'short',
				day: 'numeric',
				hour: 'numeric',
				minute: '2-digit',
				hour12: true,
			});
		}
	};

	const renderReminderItem = ({ item }) => {
		const isPast = new Date(item.remind_at) < new Date();

		return (
			<View style={ [styles.reminderCard, isPast && styles.pastReminder] }>
				<View style={ styles.reminderContent }>
					<View style={ styles.iconContainer }>
						<Ionicons
							name="time-outline"
							size={ 24 }
							color={ isPast ? '#999' : '#007AFF' }
						/>
					</View>
					<View style={ styles.textContainer }>
						<Text style={ [styles.reminderTitle, isPast && styles.pastText] }>
							{ item.title }
						</Text>
						{ item.description && (
							<Text style={ [styles.reminderDescription, isPast && styles.pastText] }>
								{ item.description }
							</Text>
						) }
						<Text style={ [styles.reminderTime, isPast && styles.pastText] }>
							{ formatDateTime(item.remind_at) }
						</Text>
					</View>
					<TouchableOpacity
						style={ styles.deleteButton }
						onPress={ () => cancelReminder(item.id, item.title) }
					>
						<Ionicons name="trash-outline" size={ 20 } color="#FF3B30" />
					</TouchableOpacity>
				</View>
			</View>
		);
	};

	if (loading) {
		return (
			<SafeAreaView style={ styles.container }>
				<View style={ styles.header }>
					<Text style={ styles.headerTitle }>Reminders</Text>
				</View>
				<View style={ styles.loadingContainer }>
					<ActivityIndicator size="large" color="#007AFF" />
				</View>
			</SafeAreaView>
		);
	}

	return (
		<SafeAreaView style={ styles.container }>
			<View style={ styles.header }>
				<Text style={ styles.headerTitle }>Reminders</Text>
				<Text style={ styles.reminderCount }>
					{ reminders.length } { reminders.length === 1 ? 'reminder' : 'reminders' }
				</Text>
			</View>

			{ reminders.length === 0 ? (
				<View style={ styles.emptyContainer }>
					<Ionicons name="alarm-outline" size={ 80 } color="#ccc" />
					<Text style={ styles.emptyText }>No reminders set</Text>
					<Text style={ styles.emptySubtext }>
						Say "Remind me to call mom tomorrow at 3pm"
					</Text>
				</View>
			) : (
				<FlatList
					data={ reminders }
					renderItem={ renderReminderItem }
					keyExtractor={ (item) => item.id.toString() }
					contentContainerStyle={ styles.listContainer }
					refreshControl={
						<RefreshControl refreshing={ refreshing } onRefresh={ onRefresh } />
					}
				/>
			) }
		</SafeAreaView>
	);
}

const styles = StyleSheet.create({
	container: {
		flex: 1,
		backgroundColor: '#f0f2f5',
	},
	header: {
		backgroundColor: '#fff',
		paddingHorizontal: 20,
		paddingVertical: 15,
		borderBottomWidth: 1,
		borderBottomColor: '#e0e0e0',
	},
	headerTitle: {
		fontSize: 28,
		fontWeight: 'bold',
		color: '#000',
	},
	reminderCount: {
		fontSize: 14,
		color: '#666',
		marginTop: 4,
	},
	loadingContainer: {
		flex: 1,
		justifyContent: 'center',
		alignItems: 'center',
	},
	listContainer: {
		padding: 15,
	},
	reminderCard: {
		backgroundColor: '#fff',
		borderRadius: 12,
		marginBottom: 12,
		shadowColor: '#000',
		shadowOffset: { width: 0, height: 2 },
		shadowOpacity: 0.1,
		shadowRadius: 4,
		elevation: 3,
	},
	pastReminder: {
		opacity: 0.6,
		backgroundColor: '#f9f9f9',
	},
	reminderContent: {
		flexDirection: 'row',
		alignItems: 'center',
		padding: 15,
	},
	iconContainer: {
		width: 40,
		height: 40,
		borderRadius: 20,
		backgroundColor: '#f0f8ff',
		justifyContent: 'center',
		alignItems: 'center',
		marginRight: 12,
	},
	textContainer: {
		flex: 1,
	},
	reminderTitle: {
		fontSize: 16,
		fontWeight: '600',
		color: '#000',
		marginBottom: 4,
	},
	reminderDescription: {
		fontSize: 14,
		color: '#666',
		marginBottom: 4,
	},
	reminderTime: {
		fontSize: 13,
		color: '#007AFF',
		fontWeight: '500',
	},
	pastText: {
		color: '#999',
	},
	deleteButton: {
		padding: 8,
	},
	emptyContainer: {
		flex: 1,
		justifyContent: 'center',
		alignItems: 'center',
		paddingHorizontal: 40,
	},
	emptyText: {
		fontSize: 20,
		fontWeight: '600',
		color: '#999',
		marginTop: 20,
		marginBottom: 10,
	},
	emptySubtext: {
		fontSize: 14,
		color: '#aaa',
		textAlign: 'center',
		lineHeight: 20,
	},
});
