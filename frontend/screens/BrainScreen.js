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
import { Ionicons, MaterialSymbols } from "@expo/vector-icons";
import { LinearGradient } from 'expo-linear-gradient';
import { BlurView } from 'expo-blur';
import { AppContext } from "../contexts/AppContext";
import DateTimePicker from '@react-native-community/datetimepicker';

export default function BrainScreen({ navigation }) {
	const {
		serverIP,
		getAssistantStats,
	} = useContext(AppContext);

	const [stats, setStats] = useState({ facts_learned: 1240, accuracy: "98%" });
	const [curiosityQuestions, setCuriosityQuestions] = useState([]);

	useEffect(() => {
		fetchBrainData();
	}, [serverIP]);

	const fetchBrainData = async () => {
		try {
			if (!serverIP) return;
			// Use real endpoints if they match schema, else fallback to dummy for demo
			let statsData = { memory: 1240 };
			try {
				const statsRes = await fetch(`http://${serverIP}:8000/stats`);
				if (statsRes.ok) statsData = await statsRes.json();
			} catch(e) {}

			setStats({
				facts_learned: statsData?.memory || statsData?.total_facts || 1240,
				accuracy: "98%" // Hardcoded demo value
			});

			let proactive = null;
			try {
				const proactiveRes = await fetch(`http://${serverIP}:8000/proactive-question`);
				if (proactiveRes.ok) proactive = await proactiveRes.json();
			} catch(e) {}

			if (proactive && proactive.has_question) {
				setCuriosityQuestions([{
					id: 1,
					text: proactive.question,
					icon: 'help-circle'
				}]);
			} else {
				// Mock data for UI demonstration
				setCuriosityQuestions([
					{
						id: 1,
						text: "I've noticed you usually grab a coffee around 8:00 AM on weekdays. Is this a consistent habit I should plan around?",
						icon: "cafe"
					},
					{
						id: 2,
						text: "Your workout sessions typically happen on Tuesdays and Thursdays. Would you like me to automatically block these times on your calendar?",
						icon: "barbell"
					}
				]);
			}
		} catch (error) {
			console.log('Error fetching brain data', error);
		}
	};

	useEffect(() => {
		loadStats();
	}, [serverIP]);

	const loadStats = async () => {
		const assistantStats = await getAssistantStats();
		if (assistantStats) {
			setStats(assistantStats);
		}
	};

	return (
		<SafeAreaView style={ styles.container } edges={ ['top', 'left', 'right'] }>
			<View style={ styles.header }>
				<TouchableOpacity style={ styles.headerButton }>
					<Ionicons name="arrow-back" size={ 24 } color="#2563EB" />
				</TouchableOpacity>
				<Text style={ styles.headerTitle }>The Brain</Text>
				<TouchableOpacity style={ styles.headerButton } onPress={() => navigation.navigate('Settings')}>
					<Ionicons name="settings" size={ 24 } color="#475569" />
				</TouchableOpacity>
			</View>

			<ScrollView contentContainerStyle={styles.scrollContent}>
				{/* Knowledge Graph Visualization Placeholder */}
				<View style={ styles.graphContainer }>
					<View style={ styles.graphBg }>
						<LinearGradient
							colors={['#2563EB', '#60A5FA']}
							style={ styles.centerNode }
						>
							<Ionicons name="hardware-chip" size={ 48 } color="#fff" />
						</LinearGradient>
						{/* Outer Nodes */}
						<View style={[styles.outerNode, { top: 40, left: 40 }]}>
							<Ionicons name="time" size={ 20 } color="#2563EB" />
						</View>
						<View style={[styles.outerNode, { bottom: 60, right: 48 }]}>
							<Ionicons name="restaurant" size={ 24 } color="#2563EB" />
						</View>
						<View style={[styles.outerNode, { top: 80, right: 32 }]}>
							<Ionicons name="car" size={ 18 } color="#2563EB" />
						</View>
						<View style={[styles.outerNode, { bottom: 40, left: 64 }]}>
							<Ionicons name="heart" size={ 30 } color="#2563EB" />
						</View>
						<Text style={ styles.graphText }>Knowledge Graph Active</Text>
					</View>
				</View>

				{/* Stats */}
				<View style={ styles.statsRow }>
					<View style={ styles.statBox }>
						<Text style={ styles.statValue }>{ stats.facts_learned }</Text>
						<Text style={ styles.statLabel }>Facts Learned</Text>
					</View>
					<View style={ styles.statBox }>
						<Text style={ styles.statValue }>{ stats.accuracy }</Text>
						<Text style={ styles.statLabel }>Accuracy Rate</Text>
					</View>
				</View>

				{/* Curiosity Questions */}
				<View style={ styles.questionsSection }>
					<View style={ styles.questionsHeader }>
						<Text style={ styles.questionsTitle }>Curiosity Questions</Text>
						<View style={ styles.questionsBadge }>
							<Text style={ styles.questionsBadgeText }>{ curiosityQuestions.length }</Text>
						</View>
					</View>

					{ curiosityQuestions.map((q) => (
						<View key={q.id} style={ styles.questionCard }>
							<View style={ styles.questionCardInner }>
								<View style={ styles.questionIconWrapper }>
									<Ionicons name={q.icon} size={ 20 } color="#2563EB" />
								</View>
								<Text style={ styles.questionText }>{q.text}</Text>
							</View>
							<View style={ styles.questionActions }>
								<TouchableOpacity style={ styles.btnConfirm }>
									<Text style={ styles.btnConfirmText }>Confirm</Text>
								</TouchableOpacity>
								<TouchableOpacity style={ styles.btnAdjust }>
									<Text style={ styles.btnAdjustText }>Adjust</Text>
								</TouchableOpacity>
							</View>
						</View>
					)) }
				</View>
			</ScrollView>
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
	scrollContent: {
		paddingBottom: 100, // accommodate tab bar
	},
	graphContainer: {
		padding: 16,
	},
	graphBg: {
		minHeight: 300,
		backgroundColor: '#fff',
		borderRadius: 16,
		borderWidth: 1,
		borderColor: '#E2E8F0',
		alignItems: 'center',
		justifyContent: 'center',
		overflow: 'hidden',
		position: 'relative',
	},
	centerNode: {
		width: 96,
		height: 96,
		borderRadius: 48,
		alignItems: 'center',
		justifyContent: 'center',
		borderWidth: 2,
		borderColor: '#fff',
		shadowColor: '#2563EB',
		shadowOffset: { width: 0, height: 4 },
		shadowOpacity: 0.3,
		shadowRadius: 10,
		elevation: 8,
		zIndex: 10,
	},
	outerNode: {
		position: 'absolute',
		backgroundColor: '#fff',
		borderRadius: 24,
		padding: 12,
		borderWidth: 1,
		borderColor: '#E2E8F0',
		shadowColor: '#000',
		shadowOffset: { width: 0, height: 2 },
		shadowOpacity: 0.05,
		shadowRadius: 5,
		elevation: 2,
	},
	graphText: {
		position: 'absolute',
		bottom: 16,
		fontFamily: 'Inter_500Medium',
		fontSize: 12,
		color: '#64748B',
		textTransform: 'uppercase',
		letterSpacing: 2,
	},
	statsRow: {
		flexDirection: 'row',
		paddingHorizontal: 16,
		gap: 16,
		marginBottom: 32,
	},
	statBox: {
		flex: 1,
		backgroundColor: '#fff',
		borderRadius: 16,
		padding: 16,
		alignItems: 'center',
		borderWidth: 1,
		borderColor: '#E2E8F0',
	},
	statValue: {
		fontFamily: 'Inter_700Bold',
		fontSize: 32,
		color: '#2563EB',
		marginBottom: 4,
	},
	statLabel: {
		fontFamily: 'Inter_500Medium',
		fontSize: 14,
		color: '#64748B',
	},
	questionsSection: {
		paddingHorizontal: 16,
	},
	questionsHeader: {
		flexDirection: 'row',
		alignItems: 'center',
		justifyContent: 'space-between',
		marginBottom: 16,
	},
	questionsTitle: {
		fontFamily: 'Inter_700Bold',
		fontSize: 20,
		color: '#0F172A',
	},
	questionsBadge: {
		backgroundColor: 'rgba(37,99,235,0.1)',
		width: 24,
		height: 24,
		borderRadius: 12,
		alignItems: 'center',
		justifyContent: 'center',
	},
	questionsBadgeText: {
		fontFamily: 'Inter_700Bold',
		fontSize: 12,
		color: '#2563EB',
	},
	questionCard: {
		backgroundColor: '#fff',
		borderRadius: 16,
		borderWidth: 1,
		borderColor: '#E2E8F0',
		marginBottom: 16,
		overflow: 'hidden',
	},
	questionCardInner: {
		flexDirection: 'row',
		padding: 20,
		gap: 16,
	},
	questionIconWrapper: {
		width: 40,
		height: 40,
		borderRadius: 20,
		backgroundColor: 'rgba(37,99,235,0.1)',
		alignItems: 'center',
		justifyContent: 'center',
	},
	questionText: {
		flex: 1,
		fontFamily: 'Inter_500Medium',
		fontSize: 14,
		color: '#0F172A',
		lineHeight: 22,
	},
	questionActions: {
		flexDirection: 'row',
		borderTopWidth: 1,
		borderTopColor: '#E2E8F0',
		backgroundColor: '#F8FAFC',
		padding: 16,
		gap: 12,
	},
	btnConfirm: {
		flex: 1,
		backgroundColor: '#2563EB',
		borderRadius: 8,
		paddingVertical: 10,
		alignItems: 'center',
	},
	btnConfirmText: {
		fontFamily: 'Inter_600SemiBold',
		color: '#fff',
		fontSize: 14,
	},
	btnAdjust: {
		flex: 1,
		backgroundColor: '#fff',
		borderWidth: 1,
		borderColor: '#E2E8F0',
		borderRadius: 8,
		paddingVertical: 10,
		alignItems: 'center',
	},
	btnAdjustText: {
		fontFamily: 'Inter_600SemiBold',
		color: '#2563EB',
		fontSize: 14,
	},
});