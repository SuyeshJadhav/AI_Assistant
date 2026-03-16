import { useEffect, useState, useContext } from 'react';
import { View, Text, StyleSheet, Modal, TouchableOpacity, ScrollView, Animated } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { BlurView } from 'expo-blur';
import { Ionicons } from '@expo/vector-icons';
import { LinearGradient } from 'expo-linear-gradient';
import { AppContext } from '../contexts/AppContext';

export default function MorningBriefing({ visible, onClose }) {
	const { serverIP } = useContext(AppContext);
	const [summary, setSummary] = useState("Traffic is light; you can leave 10 minutes later today to reach the office by 8:45 AM.");
	const fadeAnim = useState(new Animated.Value(0))[0];

	useEffect(() => {
		if (visible) {
			fetchSummary();
			Animated.timing(fadeAnim, {
				toValue: 1,
				duration: 800,
				useNativeDriver: true,
			}).start();
		} else {
			fadeAnim.setValue(0);
		}
	}, [visible]);

	const fetchSummary = async () => {
		if (!serverIP) return;
		try {
			const response = await fetch(`http://${serverIP}:8000/daily-summary`);
			if (!response.ok) return;
			const data = await response.json();
			if (data && data.summary) {
				setSummary(data.summary);
			}
		} catch (error) {
			console.log('Error fetching daily summary:', error);
		}
	};

	const schedule = [
		{ id: 1, time: '9:00 AM', title: 'Design Review', location: 'Conference Room A', icon: 'people' },
		{ id: 2, time: '12:30 PM', title: 'Lunch with Sarah', location: 'The Grove', icon: 'restaurant' },
		{ id: 3, time: '6:00 PM', title: 'Gym Session', location: 'Equinox', icon: 'barbell' }
	];

	return (
		<Modal visible={visible} transparent animationType="slide">
			<View style={styles.container}>
				<BlurView intensity={90} tint="light" style={StyleSheet.absoluteFill} />

				<SafeAreaView style={styles.safeArea}>
					<Animated.View style={[styles.content, { opacity: fadeAnim }]}>
						{/* Header */}
						<View style={styles.header}>
							<TouchableOpacity style={styles.iconBtn} onPress={onClose}>
								<Ionicons name="close" size={24} color="#0F172A" />
							</TouchableOpacity>
							<Text style={styles.headerTitle}>MORNING BRIEFING</Text>
							<TouchableOpacity style={styles.iconBtn}>
								<Ionicons name="ellipsis-horizontal" size={24} color="#0F172A" />
							</TouchableOpacity>
						</View>

						<ScrollView contentContainerStyle={styles.scrollContent} showsVerticalScrollIndicator={false}>
							{/* Greeting */}
							<View style={styles.greetingSection}>
								<Text style={styles.greetingText}>Good Morning,</Text>
								<Text style={styles.nameText}>Alex</Text>
							</View>

							{/* Aura Insight */}
							<View style={styles.insightCard}>
								<LinearGradient colors={['rgba(37,99,235,0.05)', 'rgba(124,58,237,0.05)']} style={StyleSheet.absoluteFill} />
								<View style={styles.insightIconWrapper}>
									<Ionicons name="sparkles" size={20} color="#2563EB" />
								</View>
								<View style={styles.insightTextContainer}>
									<Text style={styles.insightSubtitle}>AURA INSIGHT</Text>
									<Text style={styles.insightText}>{summary}</Text>
								</View>
							</View>

							{/* Weather */}
							<View style={styles.weatherCard}>
								<View style={styles.weatherLeft}>
									<Ionicons name="partly-sunny" size={40} color="#2563EB" style={styles.weatherIcon} />
									<View>
										<Text style={styles.weatherTemp}>68°</Text>
										<Text style={styles.weatherLocation}>San Francisco, CA</Text>
									</View>
								</View>
								<View style={styles.weatherRight}>
									<Text style={styles.weatherStatus}>Mostly Sunny</Text>
									<Text style={styles.weatherHighLow}>H: 72° L: 55°</Text>
								</View>
							</View>

							{/* Schedule */}
							<View style={styles.scheduleSection}>
								<View style={styles.scheduleHeader}>
									<Ionicons name="calendar" size={20} color="#2563EB" />
									<Text style={styles.scheduleTitle}>Today's Summary</Text>
								</View>

								{schedule.map((item) => (
									<TouchableOpacity key={item.id} style={styles.scheduleItem}>
										<View style={[styles.scheduleIconWrapper, { backgroundColor: item.id === 2 ? 'rgba(124,58,237,0.1)' : 'rgba(37,99,235,0.1)' }]}>
											<Ionicons name={item.icon} size={24} color={item.id === 2 ? '#7C3AED' : '#2563EB'} />
										</View>
										<View style={styles.scheduleItemTextContainer}>
											<Text style={styles.scheduleItemTitle}>{item.time} - {item.title}</Text>
											<Text style={styles.scheduleItemLocation}>{item.location}</Text>
										</View>
										<Ionicons name="chevron-forward" size={20} color="#94A3B8" />
									</TouchableOpacity>
								))}
							</View>
						</ScrollView>

						{/* Action Button */}
						<View style={styles.footer}>
							<TouchableOpacity style={styles.startBtn} onPress={onClose}>
								<Text style={styles.startBtnText}>Start My Day</Text>
								<Ionicons name="arrow-forward" size={20} color="#fff" />
							</TouchableOpacity>
						</View>
					</Animated.View>
				</SafeAreaView>
			</View>
		</Modal>
	);
}

const styles = StyleSheet.create({
	container: {
		flex: 1,
		backgroundColor: 'rgba(248,249,250,0.5)',
	},
	safeArea: {
		flex: 1,
	},
	content: {
		flex: 1,
	},
	header: {
		flexDirection: 'row',
		alignItems: 'center',
		justifyContent: 'space-between',
		paddingHorizontal: 16,
		paddingTop: 16,
		paddingBottom: 8,
	},
	iconBtn: {
		width: 48,
		height: 48,
		borderRadius: 24,
		backgroundColor: 'rgba(0,0,0,0.05)',
		alignItems: 'center',
		justifyContent: 'center',
	},
	headerTitle: {
		fontFamily: 'Inter_600SemiBold',
		fontSize: 12,
		color: '#0F172A',
		opacity: 0.8,
		letterSpacing: 2,
	},
	scrollContent: {
		paddingHorizontal: 24,
		paddingBottom: 40,
	},
	greetingSection: {
		marginTop: 32,
		marginBottom: 32,
		alignItems: 'center',
	},
	greetingText: {
		fontFamily: 'Outfit_300Light',
		fontSize: 40,
		color: '#0F172A',
		textAlign: 'center',
		lineHeight: 44,
	},
	nameText: {
		fontFamily: 'Outfit_700Bold',
		fontSize: 40,
		color: '#2563EB',
		textAlign: 'center',
		lineHeight: 44,
	},
	insightCard: {
		borderRadius: 16,
		padding: 20,
		flexDirection: 'row',
		alignItems: 'flex-start',
		gap: 16,
		borderWidth: 1,
		borderColor: 'rgba(37,99,235,0.1)',
		backgroundColor: 'rgba(255,255,255,0.6)',
		overflow: 'hidden',
		marginBottom: 32,
	},
	insightIconWrapper: {
		width: 40,
		height: 40,
		borderRadius: 20,
		backgroundColor: 'rgba(37,99,235,0.1)',
		alignItems: 'center',
		justifyContent: 'center',
	},
	insightTextContainer: {
		flex: 1,
	},
	insightSubtitle: {
		fontFamily: 'Inter_600SemiBold',
		fontSize: 12,
		color: '#2563EB',
		letterSpacing: 1,
		marginBottom: 4,
	},
	insightText: {
		fontFamily: 'Inter_500Medium',
		fontSize: 16,
		color: '#0F172A',
		lineHeight: 24,
	},
	weatherCard: {
		flexDirection: 'row',
		alignItems: 'center',
		justifyContent: 'space-between',
		backgroundColor: 'rgba(255,255,255,0.4)',
		borderRadius: 16,
		padding: 20,
		borderWidth: 1,
		borderColor: 'rgba(0,0,0,0.05)',
		marginBottom: 32,
	},
	weatherLeft: {
		flexDirection: 'row',
		alignItems: 'center',
		gap: 16,
	},
	weatherIcon: {
		opacity: 0.9,
	},
	weatherTemp: {
		fontFamily: 'Inter_500Medium',
		fontSize: 30,
		color: '#0F172A',
		marginBottom: 2,
	},
	weatherLocation: {
		fontFamily: 'Inter_500Medium',
		fontSize: 14,
		color: '#475569',
	},
	weatherRight: {
		alignItems: 'flex-end',
	},
	weatherStatus: {
		fontFamily: 'Inter_500Medium',
		fontSize: 14,
		color: '#0F172A',
		marginBottom: 4,
	},
	weatherHighLow: {
		fontFamily: 'Inter_400Regular',
		fontSize: 12,
		color: '#475569',
	},
	scheduleSection: {
		marginBottom: 20,
	},
	scheduleHeader: {
		flexDirection: 'row',
		alignItems: 'center',
		gap: 8,
		marginBottom: 16,
	},
	scheduleTitle: {
		fontFamily: 'Inter_700Bold',
		fontSize: 18,
		color: '#0F172A',
		letterSpacing: -0.5,
	},
	scheduleItem: {
		flexDirection: 'row',
		alignItems: 'center',
		backgroundColor: 'rgba(255,255,255,0.4)',
		borderWidth: 1,
		borderColor: 'rgba(0,0,0,0.05)',
		borderRadius: 12,
		paddingHorizontal: 16,
		paddingVertical: 12,
		marginBottom: 12,
		gap: 16,
	},
	scheduleIconWrapper: {
		width: 48,
		height: 48,
		borderRadius: 8,
		alignItems: 'center',
		justifyContent: 'center',
	},
	scheduleItemTextContainer: {
		flex: 1,
		justifyContent: 'center',
	},
	scheduleItemTitle: {
		fontFamily: 'Inter_500Medium',
		fontSize: 16,
		color: '#0F172A',
		marginBottom: 2,
	},
	scheduleItemLocation: {
		fontFamily: 'Inter_400Regular',
		fontSize: 14,
		color: '#475569',
	},
	footer: {
		padding: 24,
		paddingTop: 8,
	},
	startBtn: {
		backgroundColor: '#2563EB',
		flexDirection: 'row',
		alignItems: 'center',
		justifyContent: 'center',
		paddingVertical: 16,
		borderRadius: 12,
		gap: 8,
		shadowColor: '#2563EB',
		shadowOffset: { width: 0, height: 4 },
		shadowOpacity: 0.3,
		shadowRadius: 10,
		elevation: 8,
	},
	startBtnText: {
		fontFamily: 'Inter_600SemiBold',
		fontSize: 16,
		color: '#fff',
	}
});
