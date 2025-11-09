// screens/SettingsScreen.js
import { useContext, useState, useEffect } from "react";
import {
	ActivityIndicator,
	Alert,
	StyleSheet,
	Text,
	TextInput,
	TouchableOpacity,
	View,
	Switch,
	ScrollView,
	Platform,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { Ionicons } from "@expo/vector-icons";
import { AppContext } from "../contexts/AppContext";
import DateTimePicker from '@react-native-community/datetimepicker';

export default function SettingsScreen() {
	const {
		serverIP,
		saveServerIP,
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
		serverStatus,
		getAssistantStats,
	} = useContext(AppContext);

	const [tempIP, setTempIP] = useState(serverIP);
	const [tempLocation, setTempLocation] = useState(homeLocation);
	const [profileDoc, setProfileDoc] = useState('');
	const [isIngesting, setIsIngesting] = useState(false);
	const [stats, setStats] = useState(null);
	const [showTimePicker, setShowTimePicker] = useState(false);
	const [selectedTime, setSelectedTime] = useState(new Date());

	useEffect(() => {
		loadStats();
	}, [serverIP]);

	useEffect(() => {
		// Parse dailySummaryTime into Date object
		if (dailySummaryTime) {
			const [hours, minutes] = dailySummaryTime.split(':');
			const date = new Date();
			date.setHours(parseInt(hours), parseInt(minutes));
			setSelectedTime(date);
		}
	}, [dailySummaryTime]);

	const loadStats = async () => {
		const assistantStats = await getAssistantStats();
		if (assistantStats) {
			setStats(assistantStats);
		}
	};

	const handleSaveIP = () => {
		saveServerIP(tempIP);
		Alert.alert('Saved!', 'The server IP address has been updated.');
	};

	const handleSaveLocation = () => {
		saveHomeLocation(tempLocation);
		Alert.alert('Saved!', 'The home location has been updated.');
	};

	const handleToggleNotifications = async (value) => {
		if (value) {
			const enabled = await enableNotifications();
			if (!enabled) {
				Alert.alert(
					'Permission Required',
					'Please enable notifications in your device settings.'
				);
			}
		} else {
			await disableNotifications();
		}
	};

	const handleToggleLocationReminders = async (value) => {
		if (value) {
			const enabled = await enableLocationReminders();
			if (!enabled) {
				Alert.alert(
					'Permission Required',
					'Please enable location permissions in your device settings to use location-based reminders.'
				);
			}
		} else {
			await disableLocationReminders();
		}
	};

	const handleTimeChange = (event, selectedDate) => {
		setShowTimePicker(Platform.OS === 'ios');
		if (selectedDate) {
			setSelectedTime(selectedDate);
			const hours = selectedDate.getHours().toString().padStart(2, '0');
			const minutes = selectedDate.getMinutes().toString().padStart(2, '0');
			updateDailySummaryTime(`${hours}:${minutes}`);
		}
	};

	const handleSaveProfile = async () => {
		if (profileDoc.trim() === '') {
			Alert.alert('Empty', 'Please paste your profile text first.');
			return;
		}
		setIsIngesting(true);
		try {
			const response = await fetch(`http://${serverIP}:8000/update-profile-from-doc`, {
				method: 'POST',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify({ document: profileDoc }),
			});
			const data = await response.json();

			if (data.status === 'success') {
				Alert.alert('Profile Saved!', data.message);
				setProfileDoc('');
				loadStats(); // Refresh stats
			} else {
				Alert.alert('Error', data.message);
			}
		} catch (error) {
			Alert.alert('Connection Error', 'Could not reach the server to save your profile.');
		} finally {
			setIsIngesting(false);
		}
	};

	const handleExportMemory = async () => {
		try {
			const response = await fetch(`http://${serverIP}:8000/export-memory`);
			const data = await response.json();

			if (data.status === 'success') {
				Alert.alert(
					'Memory Exported',
					`Backup saved to server at: ${data.filepath}`
				);
			}
		} catch (error) {
			Alert.alert('Error', 'Could not export memory.');
		}
	};

	const handleClearMemory = () => {
		Alert.alert(
			'Clear All Memory?',
			'This will delete all stored facts, todos, and conversation history. This cannot be undone.',
			[
				{ text: 'Cancel', style: 'cancel' },
				{
					text: 'Clear',
					style: 'destructive',
					onPress: async () => {
						try {
							const response = await fetch(`http://${serverIP}:8000/clear-memory`, {
								method: 'POST',
							});
							if (response.ok) {
								Alert.alert('Memory Cleared', 'All data has been deleted.');
								loadStats();
							}
						} catch (error) {
							Alert.alert('Error', 'Could not clear memory.');
						}
					},
				},
			]
		);
	};

	const StatusIndicator = () => {
		if (serverStatus === 'checking') {
			return (
				<View style={ styles.statusContainer }>
					<ActivityIndicator size="small" color="#aaa" />
					<Text style={ styles.statusText }>Checking...</Text>
				</View>
			);
		}

		const color = serverStatus === 'online' ? '#28a745' : '#dc3545';
		const text = serverStatus === 'online' ? 'Online' : 'Offline';

		return (
			<View style={ styles.statusContainer }>
				<View style={ [styles.statusDot, { backgroundColor: color }] } />
				<Text style={ [styles.statusText, { color: color }] }>{ text }</Text>
			</View>
		);
	};

	return (
		<SafeAreaView style={ styles.container } edges={ ['top', 'left', 'right'] }>
			<ScrollView>
				{/* Header */ }
				<View style={ styles.header }>
					<Text style={ styles.title }>Settings</Text>
					<StatusIndicator />
				</View>

				{/* Stats Card */ }
				{ stats && (
					<View style={ styles.card }>
						<Text style={ styles.cardTitle }>📊 Assistant Stats</Text>
						<View style={ styles.statsGrid }>
							<View style={ styles.statItem }>
								<Text style={ styles.statValue }>{ stats.total_facts || 0 }</Text>
								<Text style={ styles.statLabel }>Facts Stored</Text>
							</View>
							<View style={ styles.statItem }>
								<Text style={ styles.statValue }>{ stats.pending_todos || 0 }</Text>
								<Text style={ styles.statLabel }>Pending Tasks</Text>
							</View>
							<View style={ styles.statItem }>
								<Text style={ styles.statValue }>{ stats.conversations || 0 }</Text>
								<Text style={ styles.statLabel }>Conversations</Text>
							</View>
						</View>
					</View>
				) }

				{/* Server Settings */ }
				<View style={ styles.section }>
					<Text style={ styles.sectionTitle }>🖥️ Server Connection</Text>
					<Text style={ styles.label }>Server IP Address:</Text>
					<TextInput
						style={ styles.input }
						value={ tempIP }
						onChangeText={ setTempIP }
						placeholder="e.g., 192.168.1.108"
						autoCapitalize="none"
						autoCorrect={ false }
					/>
					<TouchableOpacity style={ styles.button } onPress={ handleSaveIP }>
						<Text style={ styles.buttonText }>Save Server IP</Text>
					</TouchableOpacity>
				</View>

				{/* Location Settings */ }
				<View style={ styles.section }>
					<Text style={ styles.sectionTitle }>📍 Location Settings</Text>
					<Text style={ styles.label }>Home Location:</Text>
					<TextInput
						style={ styles.input }
						value={ tempLocation }
						onChangeText={ setTempLocation }
						placeholder="e.g., Raleigh, NC"
					/>
					<TouchableOpacity style={ styles.button } onPress={ handleSaveLocation }>
						<Text style={ styles.buttonText }>Save Home Location</Text>
					</TouchableOpacity>
				</View>

				{/* Notifications Settings */ }
				<View style={ styles.section }>
					<Text style={ styles.sectionTitle }>🔔 Notifications</Text>

					<View style={ styles.settingRow }>
						<View style={ styles.settingInfo }>
							<Text style={ styles.settingLabel }>Push Notifications</Text>
							<Text style={ styles.settingDescription }>
								Get alerts for overdue tasks
							</Text>
						</View>
						<Switch
							value={ notificationsEnabled }
							onValueChange={ handleToggleNotifications }
							trackColor={ { false: '#767577', true: '#81b0ff' } }
							thumbColor={ notificationsEnabled ? '#007AFF' : '#f4f3f4' }
						/>
					</View>

					<View style={ styles.settingRow }>
						<View style={ styles.settingInfo }>
							<Text style={ styles.settingLabel }>Location Reminders</Text>
							<Text style={ styles.settingDescription }>
								Get notified when near task locations
							</Text>
						</View>
						<Switch
							value={ locationRemindersEnabled }
							onValueChange={ handleToggleLocationReminders }
							trackColor={ { false: '#767577', true: '#81b0ff' } }
							thumbColor={ locationRemindersEnabled ? '#007AFF' : '#f4f3f4' }
						/>
					</View>

					<View style={ styles.settingRow }>
						<View style={ styles.settingInfo }>
							<Text style={ styles.settingLabel }>Daily Summary Time</Text>
							<Text style={ styles.settingDescription }>
								Currently set for { dailySummaryTime }
							</Text>
						</View>
						<TouchableOpacity
							style={ styles.timeButton }
							onPress={ () => setShowTimePicker(true) }
						>
							<Ionicons name="time-outline" size={ 24 } color="#007AFF" />
						</TouchableOpacity>
					</View>

					{ showTimePicker && (
						<DateTimePicker
							value={ selectedTime }
							mode="time"
							is24Hour={ false }
							display="default"
							onChange={ handleTimeChange }
						/>
					) }
				</View>

				{/* Profile Settings */ }
				<View style={ styles.section }>
					<Text style={ styles.sectionTitle }>👤 Your Profile</Text>
					<Text style={ styles.label }>Seed Your Profile:</Text>
					<Text style={ styles.subLabel }>
						Paste information about yourself
					</Text>
					<TextInput
						style={ [styles.input, styles.profileInput] }
						value={ profileDoc }
						onChangeText={ setProfileDoc }
						placeholder="e.g., I am a software engineer. My son, Leo, plays baseball..."
						multiline={ true }
						editable={ !isIngesting }
					/>
					<TouchableOpacity
						style={ [styles.button, isIngesting && styles.disabledButton] }
						onPress={ handleSaveProfile }
						disabled={ isIngesting }
					>
						<Text style={ styles.buttonText }>
							{ isIngesting ? 'Saving Profile...' : 'Save Profile' }
						</Text>
					</TouchableOpacity>
				</View>

				{/* Data Management */ }
				<View style={ styles.section }>
					<Text style={ styles.sectionTitle }>💾 Data Management</Text>

					<TouchableOpacity
						style={ styles.secondaryButton }
						onPress={ handleExportMemory }
					>
						<Ionicons name="download-outline" size={ 20 } color="#007AFF" />
						<Text style={ styles.secondaryButtonText }>Export Memory Backup</Text>
					</TouchableOpacity>

					<TouchableOpacity
						style={ styles.dangerButton }
						onPress={ handleClearMemory }
					>
						<Ionicons name="trash-outline" size={ 20 } color="#dc3545" />
						<Text style={ styles.dangerButtonText }>Clear All Memory</Text>
					</TouchableOpacity>
				</View>

				{/* Server Status Check */ }
				<TouchableOpacity
					style={ styles.checkButton }
					onPress={ () => checkServerStatus(tempIP) }
				>
					<Text style={ styles.checkButtonText }>Check Server Status</Text>
				</TouchableOpacity>

				<View style={ styles.footer }>
					<Text style={ styles.footerText }>
						Personal AI Assistant v1.0
					</Text>
				</View>
			</ScrollView>
		</SafeAreaView>
	);
}

const styles = StyleSheet.create({
	container: {
		flex: 1,
		backgroundColor: '#f5f5f5',
	},
	header: {
		padding: 20,
		backgroundColor: 'white',
		borderBottomWidth: 1,
		borderBottomColor: '#e0e0e0',
		flexDirection: 'row',
		justifyContent: 'space-between',
		alignItems: 'center',
	},
	title: {
		fontSize: 28,
		fontWeight: 'bold',
	},
	statusContainer: {
		flexDirection: 'row',
		alignItems: 'center',
	},
	statusDot: {
		width: 10,
		height: 10,
		borderRadius: 5,
		marginRight: 8,
	},
	statusText: {
		fontSize: 14,
	},
	card: {
		backgroundColor: 'white',
		margin: 15,
		padding: 20,
		borderRadius: 12,
		shadowColor: '#000',
		shadowOffset: { width: 0, height: 2 },
		shadowOpacity: 0.1,
		shadowRadius: 4,
		elevation: 3,
	},
	cardTitle: {
		fontSize: 18,
		fontWeight: '600',
		marginBottom: 15,
	},
	statsGrid: {
		flexDirection: 'row',
		justifyContent: 'space-around',
	},
	statItem: {
		alignItems: 'center',
	},
	statValue: {
		fontSize: 24,
		fontWeight: 'bold',
		color: '#007AFF',
	},
	statLabel: {
		fontSize: 12,
		color: '#666',
		marginTop: 4,
	},
	section: {
		backgroundColor: 'white',
		marginHorizontal: 15,
		marginBottom: 15,
		padding: 20,
		borderRadius: 12,
	},
	sectionTitle: {
		fontSize: 18,
		fontWeight: '600',
		marginBottom: 15,
	},
	label: {
		fontSize: 14,
		marginBottom: 8,
		color: '#333',
		fontWeight: '500',
	},
	subLabel: {
		fontSize: 12,
		color: '#666',
		marginBottom: 8,
	},
	input: {
		backgroundColor: '#f8f8f8',
		borderWidth: 1,
		borderColor: '#e0e0e0',
		borderRadius: 8,
		padding: 12,
		fontSize: 16,
		marginBottom: 10,
	},
	profileInput: {
		height: 100,
		textAlignVertical: 'top',
		paddingTop: 12,
	},
	button: {
		backgroundColor: '#007AFF',
		padding: 15,
		borderRadius: 8,
		alignItems: 'center',
	},
	disabledButton: {
		backgroundColor: '#b5b5b5',
	},
	buttonText: {
		color: 'white',
		fontSize: 16,
		fontWeight: '600',
	},
	secondaryButton: {
		flexDirection: 'row',
		alignItems: 'center',
		justifyContent: 'center',
		backgroundColor: '#f0f0f0',
		padding: 15,
		borderRadius: 8,
		marginBottom: 10,
	},
	secondaryButtonText: {
		color: '#007AFF',
		fontSize: 16,
		fontWeight: '600',
		marginLeft: 8,
	},
	dangerButton: {
		flexDirection: 'row',
		alignItems: 'center',
		justifyContent: 'center',
		backgroundColor: '#fff5f5',
		padding: 15,
		borderRadius: 8,
		borderWidth: 1,
		borderColor: '#dc3545',
	},
	dangerButtonText: {
		color: '#dc3545',
		fontSize: 16,
		fontWeight: '600',
		marginLeft: 8,
	},
	settingRow: {
		flexDirection: 'row',
		justifyContent: 'space-between',
		alignItems: 'center',
		paddingVertical: 12,
		borderBottomWidth: 1,
		borderBottomColor: '#f0f0f0',
	},
	settingInfo: {
		flex: 1,
		marginRight: 12,
	},
	settingLabel: {
		fontSize: 16,
		fontWeight: '500',
		marginBottom: 4,
	},
	settingDescription: {
		fontSize: 13,
		color: '#666',
	},
	timeButton: {
		padding: 8,
	},
	checkButton: {
		marginHorizontal: 15,
		marginVertical: 10,
		alignItems: 'center',
		padding: 12,
	},
	checkButtonText: {
		color: '#007AFF',
		fontSize: 14,
	},
	footer: {
		padding: 20,
		alignItems: 'center',
	},
	footerText: {
		fontSize: 12,
		color: '#999',
	},
});