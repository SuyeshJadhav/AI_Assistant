// screens/RemindersScreen.js
import { useEffect, useState, useContext } from 'react';
import {
	View, Text, StyleSheet, FlatList, TouchableOpacity,
	RefreshControl, Alert, ActivityIndicator, ImageBackground, Animated, Easing
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons, MaterialSymbols } from '@expo/vector-icons';
import { AppContext } from '../contexts/AppContext';
import reminderApi from '../services/reminderApi';

export default function RemindersScreen() {
	const { serverIP } = useContext(AppContext);
	const [reminders, setReminders] = useState([]);
	const [loading, setLoading] = useState(true);
	const [refreshing, setRefreshing] = useState(false);
	const [pulseAnim] = useState(new Animated.Value(1));

	useEffect(() => {
		if (serverIP) {
			fetchReminders();
		}

		Animated.loop(
			Animated.sequence([
				Animated.timing(pulseAnim, { toValue: 1.5, duration: 1500, easing: Easing.inOut(Easing.ease), useNativeDriver: true }),
				Animated.timing(pulseAnim, { toValue: 1, duration: 1500, easing: Easing.inOut(Easing.ease), useNativeDriver: true })
			])
		).start();
	}, [serverIP]);

	const fetchReminders = async () => {
		try {
			if (!serverIP) return;

			// Check location reminders
			let locationData = { reminders: [] };
			try {
				const res = await fetch(`http://${serverIP}:8000/check-location-reminders`, {
					method: 'POST',
					headers: { 'Content-Type': 'application/json' },
					body: JSON.stringify({
						latitude: 40.7128, // Mock coords for demo
						longitude: -74.0060,
						radius: 5000
					})
				});
				if (res.ok) {
					locationData = await res.json();
				}
			} catch(e) {}

			// Get time reminders
			const timeData = await reminderApi.getAll().catch(() => ({ reminders: [] }));

			// Combine and format for UI
			const combined = [
				...(locationData.reminders || []),
				...(timeData.reminders || [])
			];

			// Map to UI specific format, mock some data if empty
			if (combined.length === 0) {
				setReminders([
					{ id: '1', title: 'Whole Foods Market', description: 'Pick up almond milk, avocados, and fresh basil.', distance: '0.2 mi', isPriority: true, icon: 'cart' },
					{ id: '2', title: 'Amazon Locker - Solar', description: 'Return package (Code: 8492-AX)', distance: '0.8 mi', isPriority: false, icon: 'cube' }
				]);
			} else {
				setReminders(combined.map((r, i) => ({
					id: r.id || String(i),
					title: r.title || r.task || 'Reminder',
					description: r.description || r.task || '',
					distance: r.distance || '1.2 mi',
					isPriority: i === 0,
					icon: 'location'
				})));
			}
		} catch (error) {
			console.error('Error fetching reminders:', error);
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

	const renderReminderItem = ({ item }) => {
		return (
			<View style={ [styles.reminderCard, item.isPriority && styles.priorityCard] }>
				{item.isPriority && <View style={ styles.priorityIndicator } />}
				<View style={ styles.reminderContent }>
					<View style={ [styles.iconBox, item.isPriority ? styles.iconBoxPriority : styles.iconBoxNormal] }>
						<Ionicons name={item.icon} size={24} color={item.isPriority ? "#7C3AED" : "#64748B"} />
					</View>
					<View style={ styles.textContainer }>
						<View style={ styles.titleRow }>
							<Text style={ styles.reminderTitle } numberOfLines={1}>{ item.title }</Text>
							<Text style={ [styles.distanceText, item.isPriority && styles.distanceTextPriority] }>{ item.distance }</Text>
						</View>
						<Text style={ styles.reminderDescription } numberOfLines={1}>{ item.description }</Text>
						<View style={ styles.actionButtons }>
							<TouchableOpacity style={ styles.actionBtnPrimary }>
								<Text style={ styles.actionBtnPrimaryText }>Route</Text>
							</TouchableOpacity>
							{item.isPriority && (
								<TouchableOpacity style={ styles.actionBtnSecondary }>
									<Text style={ styles.actionBtnSecondaryText }>Snooze</Text>
								</TouchableOpacity>
							)}
						</View>
					</View>
				</View>
			</View>
		);
	};

	if (loading) {
		return (
			<SafeAreaView style={ styles.container }>
				<View style={ styles.header }>
					<Text style={ styles.headerTitle }>Contextual Reminders</Text>
				</View>
				<View style={ styles.loadingContainer }>
					<ActivityIndicator size="large" color="#2563EB" />
				</View>
			</SafeAreaView>
		);
	}

	return (
		<SafeAreaView style={ styles.container } edges={ ['top', 'left', 'right'] }>
			<View style={ styles.header }>
				<TouchableOpacity style={ styles.headerButton }>
					<Ionicons name="arrow-back" size={ 24 } color="#475569" />
				</TouchableOpacity>
				<Text style={ styles.headerTitle }>Contextual Reminders</Text>
				<View style={{ width: 40 }} />
			</View>

			<View style={ styles.tabBar }>
				<TouchableOpacity style={ styles.tabItem }>
					<Text style={ styles.tabText }>Calendar</Text>
				</TouchableOpacity>
				<TouchableOpacity style={ [styles.tabItem, styles.tabItemActive] }>
					<Text style={ [styles.tabText, styles.tabTextActive] }>Spatial</Text>
				</TouchableOpacity>
			</View>

			<FlatList
				data={ reminders }
				keyExtractor={ (item) => item.id.toString() }
				renderItem={ renderReminderItem }
				contentContainerStyle={ styles.listContainer }
				refreshControl={
					<RefreshControl refreshing={ refreshing } onRefresh={ onRefresh } tintColor="#2563EB" />
				}
				ListHeaderComponent={ () => (
					<>
						<View style={ styles.mapContainer }>
							<ImageBackground
								source={{uri: 'https://lh3.googleusercontent.com/aida-public/AB6AXuDP7eK-ZpuHg9olpGaMR6Jc232x4NVzDU24XgLunOXB2HD7FQTKyNhmiS39ArYtmfPSW3heaE0TXrJ50i8d1la_qRScU_-gMU6HHdJ-9OrKN-akidEP8SRhZIUJjppt35f6fGBE5n2HJwLTXszZWZJO5YPs1lIdYfqOsWWcKNeL8TIps4kJwkraCqKDiuxHjMc2TGgQn502k3rmNb-h8Ldh4TcHTs1y8XG8cWrAN3yQ6WG-aE7NYMUmpQPyiCJv2u1NGFGGHKyFNThl'}}
								style={ styles.mapImage }
								resizeMode="cover"
							>
								{/* Mock Map Markers */}
								<View style={[styles.marker, { top: '33%', left: '25%' }]}>
									<Animated.View style={[styles.markerPulse, { transform: [{ scale: pulseAnim }], opacity: Animated.subtract(1, Animated.divide(pulseAnim, 1.5)) }]} />
									<View style={styles.markerInnerPriority}>
										<Ionicons name="cart" size={20} color="#2563EB" />
									</View>
								</View>

								<View style={[styles.marker, { top: '50%', right: '33%' }]}>
									<View style={styles.markerInner}>
										<Ionicons name="cafe" size={20} color="#64748B" />
									</View>
								</View>

								{/* User Location */}
								<View style={[styles.userLocation, { bottom: '25%', left: '50%' }]}>
									<View style={styles.userDot} />
								</View>
							</ImageBackground>
						</View>
						<View style={ styles.listHeader }>
							<Text style={ styles.listTitle }>Nearby Tasks</Text>
							<View style={ styles.badge }>
								<Text style={ styles.badgeText }>{reminders.length} Active</Text>
							</View>
						</View>
					</>
				)}
			/>
		</SafeAreaView>
	);
}

const styles = StyleSheet.create({
	container: {
		flex: 1,
		backgroundColor: '#F8F9FA',
	},
	header: {
		flexDirection: 'row',
		alignItems: 'center',
		justifyContent: 'space-between',
		paddingHorizontal: 16,
		paddingVertical: 12,
		borderBottomWidth: 1,
		borderBottomColor: '#E2E8F0',
		backgroundColor: 'rgba(248,249,250,0.9)',
	},
	headerButton: {
		width: 40,
		height: 40,
		borderRadius: 20,
		alignItems: 'center',
		justifyContent: 'center',
	},
	headerTitle: {
		fontFamily: 'Inter_700Bold',
		fontSize: 18,
		color: '#0F172A',
		letterSpacing: -0.5,
	},
	tabBar: {
		flexDirection: 'row',
		borderBottomWidth: 1,
		borderBottomColor: '#E2E8F0',
		backgroundColor: 'rgba(248,249,250,0.8)',
		paddingHorizontal: 16,
	},
	tabItem: {
		flex: 1,
		alignItems: 'center',
		paddingVertical: 16,
		borderBottomWidth: 2,
		borderBottomColor: 'transparent',
	},
	tabItemActive: {
		borderBottomColor: '#2563EB',
	},
	tabText: {
		fontFamily: 'Inter_600SemiBold',
		fontSize: 14,
		color: '#475569',
	},
	tabTextActive: {
		color: '#2563EB',
	},
	loadingContainer: {
		flex: 1,
		justifyContent: 'center',
		alignItems: 'center',
	},
	listContainer: {
		padding: 16,
		paddingBottom: 100, // accommodate tab bar
	},
	mapContainer: {
		width: '100%',
		aspectRatio: 4/3,
		borderRadius: 16,
		overflow: 'hidden',
		borderWidth: 1,
		borderColor: '#E2E8F0',
		marginBottom: 16,
	},
	mapImage: {
		width: '100%',
		height: '100%',
		position: 'relative',
	},
	marker: {
		position: 'absolute',
		alignItems: 'center',
		justifyContent: 'center',
	},
	markerPulse: {
		position: 'absolute',
		width: 48,
		height: 48,
		borderRadius: 24,
		backgroundColor: 'rgba(37,99,235,0.4)',
	},
	markerInnerPriority: {
		width: 36,
		height: 36,
		borderRadius: 18,
		backgroundColor: 'rgba(37,99,235,0.1)',
		borderWidth: 1,
		borderColor: 'rgba(37,99,235,0.4)',
		alignItems: 'center',
		justifyContent: 'center',
		backgroundColor: 'rgba(255,255,255,0.9)',
	},
	markerInner: {
		width: 36,
		height: 36,
		borderRadius: 18,
		backgroundColor: 'rgba(255,255,255,0.9)',
		borderWidth: 1,
		borderColor: '#E2E8F0',
		alignItems: 'center',
		justifyContent: 'center',
		shadowColor: '#000',
		shadowOffset: { width: 0, height: 2 },
		shadowOpacity: 0.1,
		shadowRadius: 4,
		elevation: 2,
	},
	userLocation: {
		position: 'absolute',
		width: 16,
		height: 16,
		borderRadius: 8,
		backgroundColor: 'rgba(255,255,255,1)',
		alignItems: 'center',
		justifyContent: 'center',
		shadowColor: '#2563EB',
		shadowOffset: { width: 0, height: 0 },
		shadowOpacity: 0.8,
		shadowRadius: 10,
		elevation: 5,
		marginLeft: -8,
		marginBottom: -8,
	},
	userDot: {
		width: 12,
		height: 12,
		borderRadius: 6,
		backgroundColor: '#2563EB',
	},
	listHeader: {
		flexDirection: 'row',
		alignItems: 'center',
		justifyContent: 'space-between',
		marginBottom: 12,
	},
	listTitle: {
		fontFamily: 'Inter_700Bold',
		fontSize: 18,
		color: '#0F172A',
	},
	badge: {
		backgroundColor: 'rgba(37,99,235,0.1)',
		paddingHorizontal: 12,
		paddingVertical: 4,
		borderRadius: 12,
	},
	badgeText: {
		fontFamily: 'Inter_600SemiBold',
		fontSize: 12,
		color: '#2563EB',
	},
	reminderCard: {
		backgroundColor: '#fff',
		borderRadius: 16,
		marginBottom: 12,
		borderWidth: 1,
		borderColor: '#E2E8F0',
		overflow: 'hidden',
		shadowColor: '#000',
		shadowOffset: { width: 0, height: 2 },
		shadowOpacity: 0.05,
		shadowRadius: 4,
		elevation: 2,
	},
	priorityCard: {
		borderColor: 'rgba(124,58,237,0.3)',
	},
	priorityIndicator: {
		position: 'absolute',
		left: 0,
		top: 0,
		bottom: 0,
		width: 4,
		backgroundColor: '#7C3AED',
		shadowColor: '#7C3AED',
		shadowOffset: { width: 0, height: 0 },
		shadowOpacity: 0.6,
		shadowRadius: 8,
	},
	reminderContent: {
		flexDirection: 'row',
		padding: 16,
		gap: 16,
	},
	iconBox: {
		width: 48,
		height: 48,
		borderRadius: 12,
		alignItems: 'center',
		justifyContent: 'center',
	},
	iconBoxPriority: {
		backgroundColor: 'rgba(124,58,237,0.1)',
		borderWidth: 1,
		borderColor: 'rgba(124,58,237,0.2)',
	},
	iconBoxNormal: {
		backgroundColor: '#F8FAFC',
		borderWidth: 1,
		borderColor: '#E2E8F0',
	},
	textContainer: {
		flex: 1,
	},
	titleRow: {
		flexDirection: 'row',
		justifyContent: 'space-between',
		alignItems: 'flex-start',
		marginBottom: 4,
	},
	reminderTitle: {
		flex: 1,
		fontFamily: 'Inter_600SemiBold',
		fontSize: 16,
		color: '#0F172A',
	},
	distanceText: {
		fontFamily: 'Inter_500Medium',
		fontSize: 12,
		color: '#64748B',
		marginLeft: 8,
	},
	distanceTextPriority: {
		color: '#7C3AED',
	},
	reminderDescription: {
		fontFamily: 'Inter_400Regular',
		fontSize: 14,
		color: '#475569',
		marginBottom: 12,
	},
	actionButtons: {
		flexDirection: 'row',
		gap: 8,
	},
	actionBtnPrimary: {
		backgroundColor: 'rgba(37,99,235,0.1)',
		paddingHorizontal: 16,
		paddingVertical: 8,
		borderRadius: 20,
		borderWidth: 1,
		borderColor: 'rgba(37,99,235,0.2)',
	},
	actionBtnPrimaryText: {
		fontFamily: 'Inter_500Medium',
		fontSize: 12,
		color: '#2563EB',
	},
	actionBtnSecondary: {
		backgroundColor: '#F1F5F9',
		paddingHorizontal: 16,
		paddingVertical: 8,
		borderRadius: 20,
		borderWidth: 1,
		borderColor: '#E2E8F0',
	},
	actionBtnSecondaryText: {
		fontFamily: 'Inter_500Medium',
		fontSize: 12,
		color: '#475569',
	}
});
