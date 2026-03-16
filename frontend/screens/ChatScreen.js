import { Audio } from "expo-av";
import { useEffect, useState, useRef, useContext } from "react";
import {
	StatusBar, StyleSheet, Text, TouchableOpacity, View,
	ScrollView, ActivityIndicator, KeyboardAvoidingView,
	Platform, TextInput, Animated, Keyboard, Easing
} from "react-native";
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons, MaterialSymbols } from "@expo/vector-icons";
import { LinearGradient } from 'expo-linear-gradient';
import { BlurView } from 'expo-blur';
import { AppContext } from "../contexts/AppContext";
import { useBottomTabBarHeight } from "@react-navigation/bottom-tabs";
import * as Notifications from 'expo-notifications';

import 'react-native-get-random-values';
import { v4 as uuidv4 } from 'uuid';
import * as Location from 'expo-location';
import { NotificationService } from '../notifications/NotificationService';
import MorningBriefing from './MorningBriefing';

export default function ChatScreen({ navigation }) {
	const { serverIP, homeLocation } = useContext(AppContext);
	const [recording, setRecording] = useState(null);
	const [permissionResponse, requestPermission] = Audio.usePermissions();
	const [isProcessing, setIsProcessing] = useState(false);
	const [chatMessages, setChatMessages] = useState([
		{ role: 'assistant', content: 'Hello! Press the button to speak or type a message.' }
	]);
	const [statusMessage, setStatusMessage] = useState('Ready');
	const [conversationHistory, setConversationHistory] = useState([]);
	const [textInput, setTextInput] = useState('');
	const [suggestions, setSuggestions] = useState([]);
	const [typingIndicator, setTypingIndicator] = useState(false);
	const [isKeyboardVisible, setIsKeyboardVisible] = useState(false);
	const tabBarHeight = useBottomTabBarHeight();

	// <--- MERGED: State for Session & Location ---
	const [sessionId, setSessionId] = useState(null);
	const [currentLocation, setCurrentLocation] = useState(null);
	const [proactiveInsight, setProactiveInsight] = useState(null);
	const [showMorningBriefing, setShowMorningBriefing] = useState(false);

	const scrollViewRef = useRef();
	const pulseAnim = useRef(new Animated.Value(1)).current;
	const glowAnim = useRef(new Animated.Value(0.4)).current;

	const TRANSCRIBE_URL = `http://${serverIP}:8000/transcribe`;
	const CHAT_URL = `http://${serverIP}:8000/chat`;
	// <--- MERGED: Proactive Endpoint ---
	const PROACTIVE_URL = `http://${serverIP}:8000/proactive-question`;

	// Setup Effect - Run once on mount
	useEffect(() => {
		// 1. Generate Session ID (only once)
		setSessionId(uuidv4());

		// 2. Audio Permissions
		if (!permissionResponse?.granted) {
			requestPermission();
		}

		// 3. Location Permissions & Fetch
		(async () => {
			let { status } = await Location.requestForegroundPermissionsAsync();
			if (status !== 'granted') {
				console.log('Permission to access location was denied');
				return;
			}
			let location = await Location.getCurrentPositionAsync({});
			setCurrentLocation({
				latitude: location.coords.latitude,
				longitude: location.coords.longitude
			});
		})();

		// 4. Request Notification Permissions
		(async () => {
			const { status } = await Notifications.requestPermissionsAsync();
			if (status !== 'granted') {
				console.log('Notification permission not granted');
			}
		})();
	}, []);

	// Check for Proactive Questions and Sync Reminders when server IP is available
	useEffect(() => {
		if (serverIP) {
			checkForProactiveQuestion();
			syncReminders();

			// Show morning briefing on app start (mock condition)
			setTimeout(() => {
				setShowMorningBriefing(true);
			}, 1000);
		}
	}, [serverIP]);

	// Sync time-based reminders with local notifications
	const syncReminders = async () => {
		try {
			const notificationService = new NotificationService(serverIP);
			const count = await notificationService.syncTimeReminders();
			console.log(`Synced ${count} reminders`);
		} catch (error) {
			console.error('Error syncing reminders:', error);
		}
	};

	useEffect(() => {
		if (scrollViewRef.current) {
			scrollViewRef.current.scrollToEnd({ animated: true });
		}
	}, [chatMessages, typingIndicator]);

	// Animated typing indicator and pulse
	useEffect(() => {
		if (typingIndicator || recording) {
			Animated.loop(
				Animated.parallel([
					Animated.sequence([
						Animated.timing(pulseAnim, { toValue: 1.5, duration: 1000, easing: Easing.inOut(Easing.ease), useNativeDriver: true }),
						Animated.timing(pulseAnim, { toValue: 1, duration: 1000, easing: Easing.inOut(Easing.ease), useNativeDriver: true }),
					]),
					Animated.sequence([
						Animated.timing(glowAnim, { toValue: 1, duration: 1000, easing: Easing.inOut(Easing.ease), useNativeDriver: true }),
						Animated.timing(glowAnim, { toValue: 0.4, duration: 1000, easing: Easing.inOut(Easing.ease), useNativeDriver: true }),
					])
				])
			).start();
		} else {
			Animated.timing(pulseAnim, { toValue: 1, duration: 500, useNativeDriver: true }).start();
			Animated.timing(glowAnim, { toValue: 0.4, duration: 500, useNativeDriver: true }).start();
		}
	}, [typingIndicator, recording]);

	useEffect(() => {
		const keyboardDidShowListener = Keyboard.addListener('keyboardDidShow', () => setIsKeyboardVisible(true));
		const keyboardDidHideListener = Keyboard.addListener('keyboardDidHide', () => setIsKeyboardVisible(false));
		return () => {
			keyboardDidShowListener.remove();
			keyboardDidHideListener.remove();
		};
	}, []);

	const checkForProactiveQuestion = async () => {
		if (!serverIP) return;

		try {
			console.log("Checking for proactive questions...");

			// Add timeout to prevent hanging
			const controller = new AbortController();
			const timeoutId = setTimeout(() => controller.abort(), 5000);

			const response = await fetch(PROACTIVE_URL, {
				method: 'GET',
				signal: controller.signal,
			});

			clearTimeout(timeoutId);

			if (!response.ok) {
				console.log('Proactive question request failed:', response.status);
				return;
			}

			const data = await response.json();

			if (data.has_question && data.question) {
				console.log("Proactive question received:", data.question);
				// Set Proactive Insight
				setProactiveInsight(data.question);
				setSuggestions(["Remind Me", "Dismiss"]);
			}
		} catch (error) {
			if (error.name === 'AbortError') {
				console.log('Proactive question request timed out');
			} else {
				console.log("Failed to fetch proactive question:", error);
			}
		}
	}

	const addChatMessage = (role, content, newSuggestions = []) => {
		setChatMessages(prevMessages => [...prevMessages, { role, content }]);
		if (newSuggestions && newSuggestions.length > 0) {
			setSuggestions(newSuggestions);
		} else {
			setSuggestions([]);
		}
	};

	const getQuickActions = () => {
		const lastMessage = chatMessages[chatMessages.length - 1];
		const lastContent = lastMessage?.content.toLowerCase() || '';
		const actions = [];

		if (lastContent.includes('remind') || lastContent.includes('task')) {
			actions.push({ icon: 'list', text: 'To-Dos', action: 'view_todos' });
		}
		if (lastContent.includes('location') || lastContent.includes('place')) {
			actions.push({ icon: 'location', text: 'Location', action: 'location_reminder' });
		}
		actions.push(
			{ icon: 'time', text: "Schedule", action: 'check_schedule' },
			{ icon: 'person', text: 'Profile', action: 'profile_info' },
		);
		return actions.slice(0, 4);
	};

	async function startRecording() {
		try {
			if (!permissionResponse?.granted) {
				setStatusMessage('Microphone permission needed.');
				await requestPermission();
				return;
			}
			await Audio.setAudioModeAsync({ allowsRecordingIOS: true, playsInSilentModeIOS: true });
			const { recording } = await Audio.Recording.createAsync(Audio.RecordingOptionsPresets.HIGH_QUALITY);
			setRecording(recording);
			setStatusMessage('Recording...');
		} catch (err) {
			console.error("Failed to start recording", err);
			setStatusMessage('Failed to start recording.');
		}
	}

	async function stopRecording() {
		if (!recording) return;

		setIsProcessing(true);
		setTypingIndicator(true);
		setStatusMessage("Transcribing...");
		setRecording(undefined);
		await recording.stopAndUnloadAsync();
		await Audio.setAudioModeAsync({ allowsRecordingIOS: false });
		const uri = recording.getURI();

		const formData = new FormData();
		formData.append("audio_file", { uri: uri, name: "audio.m4a", type: "audio/m4a" });

		try {
			if (!serverIP) {
				setStatusMessage("Server IP not set.");
				setIsProcessing(false);
				setTypingIndicator(false);
				return;
			}

			const transcribeResponse = await fetch(TRANSCRIBE_URL, {
				method: "POST",
				body: formData,
				headers: { "Content-Type": "multipart/form-data" },
			});
			const transcribeData = await transcribeResponse.json();
			const userText = transcribeData.text;

			if (!userText) {
				setStatusMessage('No speech detected. Please try again.');
				setIsProcessing(false);
				setTypingIndicator(false);
				return;
			}
			addChatMessage('user', userText);

			setStatusMessage('Assistant is thinking...');

			// Build chat payload per API docs
			const chatPayload = {
				message: userText,
				history: conversationHistory.length > 0 ? conversationHistory : chatMessages.slice(0, -1),
				source: "voice",
				home_location: homeLocation || undefined,
				session_id: sessionId,
			};

			// Add location if available
			if (currentLocation) {
				chatPayload.latitude = currentLocation.latitude;
				chatPayload.longitude = currentLocation.longitude;
			}

			const chatResponse = await fetch(CHAT_URL, {
				method: "POST",
				headers: { "Content-Type": "application/json" },
				body: JSON.stringify(chatPayload),
			});

			const chatData = await chatResponse.json();
			const assistantResponse = chatData.response;
			const audioUrl = chatData.audio_url;

			setTypingIndicator(false);
			addChatMessage('assistant', assistantResponse);

			// Update conversation history from server response
			if (chatData.history) {
				setConversationHistory(chatData.history);
			}

			if (audioUrl) {
				const fullAudioUrl = `http://${serverIP}:8000${audioUrl}`;
				try {
					await Audio.setAudioModeAsync({ allowsRecordingIOS: false, playsInSilentModeIOS: true });
					const { sound } = await Audio.Sound.createAsync({ uri: fullAudioUrl }, { shouldPlay: true });

					sound.setOnPlaybackStatusUpdate((status) => {
						if (status.didJustFinish) {
							sound.unloadAsync();
						}
					});
				} catch (e) {
					console.error("Error playing audio response:", e);
				}
			}

			setStatusMessage('Ready');
		} catch (error) {
			console.error('Error during communication:', error);
			addChatMessage('assistant', 'Sorry, I had an error connecting. Please try again.');
			setStatusMessage("Error: Could not connect to server.");
			setTypingIndicator(false);
		} finally {
			setIsProcessing(false);
		}
	}

	async function handleSendText() {
		if (textInput.trim() === '') return;

		const userText = textInput;
		addChatMessage('user', userText);
		setTextInput('');
		setIsProcessing(true);
		setTypingIndicator(true);
		setStatusMessage('Assistant is thinking...');

		try {
			// Build chat payload per API docs
			const chatPayload = {
				message: userText,
				history: conversationHistory.length > 0 ? conversationHistory : chatMessages.slice(0, -1),
				source: "text",
				home_location: homeLocation || undefined,
				session_id: sessionId,
			};

			// Add location if available
			if (currentLocation) {
				chatPayload.latitude = currentLocation.latitude;
				chatPayload.longitude = currentLocation.longitude;
			}
			const chatResponse = await fetch(CHAT_URL, {
				method: "POST",
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify(chatPayload),
			});
			const chatData = await chatResponse.json();

			const assistantResponse = chatData.response;

			setTypingIndicator(false);
			addChatMessage('assistant', assistantResponse);

			// Update conversation history from server response
			if (chatData.history) {
				setConversationHistory(chatData.history);
			}
			setStatusMessage('Ready');

			// Handle Audio if text response also generates speech
			if (chatData.audio_url) {
				const fullAudioUrl = `http://${serverIP}:8000${chatData.audio_url}`;
				try {
					await Audio.setAudioModeAsync({ allowsRecordingIOS: false, playsInSilentModeIOS: true });
					const { sound } = await Audio.Sound.createAsync({ uri: fullAudioUrl }, { shouldPlay: true });

					sound.setOnPlaybackStatusUpdate((status) => {
						if (status.didJustFinish) {
							sound.unloadAsync();
						}
					});
				} catch (e) {
					console.error("Error playing audio response:", e);
				}
			}

		} catch (error) {
			console.error('Error during communication:', error);
			addChatMessage('assistant', 'Sorry, I had an error connecting. Please try again.');
			setStatusMessage("Error: Could not connect to server.");
			setTypingIndicator(false);
		} finally {
			setIsProcessing(false);
		}
	}

	const handleSuggestionTap = (suggestion) => {
		setTextInput(suggestion);
	};

	const handleQuickAction = (action) => {
		switch (action) {
			case 'view_todos':
				setTextInput("Show me my to-do list");
				break;
			case 'check_schedule':
				setTextInput("What's on my schedule today?");
				break;
			case 'profile_info':
				setTextInput("Tell me what you know about me");
				break;
			case 'location_reminder':
				setTextInput("Add a location-based reminder");
				break;
		}
	};

	return (
		<SafeAreaView style={ styles.container } edges={ ['top', 'left', 'right'] }>
			<MorningBriefing
				visible={showMorningBriefing}
				onClose={() => setShowMorningBriefing(false)}
			/>
			<View style={ styles.header }>
				<TouchableOpacity style={ styles.headerButton }>
					<Ionicons name="menu" size={ 24 } color="#475569" />
				</TouchableOpacity>
				<Text style={ styles.headerTitle }>Aura</Text>
				<TouchableOpacity style={ styles.headerButton } onPress={() => navigation.navigate('Settings')}>
					<Ionicons name="settings" size={ 24 } color="#475569" />
				</TouchableOpacity>
			</View>

			<View style={ styles.mainContent }>
				{ proactiveInsight && (
					<BlurView intensity={ 60 } tint="light" style={ styles.insightCard }>
						<View style={ styles.insightHeader }>
							<Ionicons name="sparkles" size={ 16 } color="#7C3AED" />
							<Text style={ styles.insightSubtitle }>PROACTIVE INSIGHT</Text>
							<TouchableOpacity onPress={ () => setProactiveInsight(null) }>
								<Ionicons name="close" size={ 20 } color="#475569" />
							</TouchableOpacity>
						</View>
						<Text style={ styles.insightText }>{ proactiveInsight }</Text>
						<View style={ styles.insightActions }>
							<TouchableOpacity style={ styles.insightBtnPrimary }>
								<Ionicons name="notifications" size={ 16 } color="#fff" />
								<Text style={ styles.insightBtnPrimaryText }>Remind Me</Text>
							</TouchableOpacity>
							<TouchableOpacity style={ styles.insightBtnSecondary } onPress={ () => setProactiveInsight(null) }>
								<Text style={ styles.insightBtnSecondaryText }>Dismiss</Text>
							</TouchableOpacity>
						</View>
					</BlurView>
				) }

				<View style={ styles.pulseContainer }>
					<Animated.View style={[styles.pulseCircle, { transform: [{ scale: pulseAnim }], opacity: glowAnim }]} />
					<Animated.View style={[styles.pulseCircleInner, { transform: [{ scale: Animated.multiply(pulseAnim, 0.8) }] }]} />
					<LinearGradient
						colors={['#2563EB', '#7C3AED']}
						style={styles.centerMic}
					>
						<Ionicons name={ recording ? "mic" : "mic-outline" } size={ 40 } color="#fff" />
					</LinearGradient>
				</View>

				<View style={ styles.statusContainer }>
					<Text style={ styles.statusLabel }>{ recording ? 'LISTENING' : (isProcessing ? 'THINKING' : 'READY') }</Text>
					<Text style={ styles.statusText }>
						{ chatMessages[chatMessages.length - 1]?.content || '"Hey Aura, what\'s my..."' }
					</Text>
				</View>
			</View>

			{/* Recent Flow (Chat History) */}
			<View style={ styles.historyContainer }>
				<Text style={ styles.historyTitle }>Recent Flow</Text>
				<ScrollView
					style={ styles.historyScroll }
					contentContainerStyle={ styles.historyContent }
					ref={ scrollViewRef }
					showsVerticalScrollIndicator={ false }
				>
					{ chatMessages.slice(0, -1).map((msg, index) => (
						<View key={ index } style={ [
							styles.historyItem,
							msg.role === 'user' ? styles.historyItemUser : styles.historyItemAssistant
						] }>
							<View style={ [styles.historyIcon, msg.role === 'user' ? styles.historyIconUser : styles.historyIconAssistant] }>
								<Ionicons name={msg.role === 'user' ? 'person' : 'sparkles'} size={16} color={msg.role === 'user' ? '#475569' : '#2563EB'} />
							</View>
							<View style={ styles.historyTextContainer }>
								<Text style={ styles.historyRole }>{msg.role === 'user' ? 'You' : 'Aura'}</Text>
								<Text style={ styles.historyMessage }>{ msg.content }</Text>
							</View>
						</View>
					)) }
					{typingIndicator && (
						<View style={ [styles.historyItem, styles.historyItemAssistant] }>
							<View style={ [styles.historyIcon, styles.historyIconAssistant] }>
								<Ionicons name='sparkles' size={16} color='#2563EB' />
							</View>
							<View style={ styles.historyTextContainer }>
								<Text style={ styles.historyRole }>Aura</Text>
								<Text style={ styles.historyMessage }>Thinking...</Text>
							</View>
						</View>
					)}
				</ScrollView>
			</View>

			<KeyboardAvoidingView
				behavior={ Platform.OS === "ios" ? "padding" : undefined }
				keyboardVerticalOffset={ Platform.OS === "ios" ? tabBarHeight : 0 }
				style={ styles.bottomContainer }
			>
				{/* Smart Suggestions */ }
				{ suggestions.length > 0 && (
					<ScrollView
						horizontal
						style={ styles.suggestionsContainer }
						showsHorizontalScrollIndicator={ false }
					>
						{ suggestions.map((suggestion, index) => (
							<TouchableOpacity
								key={ index }
								style={ styles.suggestionChip }
								onPress={ () => handleSuggestionTap(suggestion) }
							>
								<Text style={ styles.suggestionText }>{ suggestion }</Text>
							</TouchableOpacity>
						)) }
					</ScrollView>
				) }

				<View style={ styles.inputContainer }>
					<TextInput
						multiline
						style={ styles.textInput }
						value={ textInput }
						onChangeText={ setTextInput }
						placeholder={ recording ? "Recording..." : "Type or hold mic..." }
						placeholderTextColor="#94A3B8"
						editable={ !isProcessing && !recording }
					/>
					<View style={ styles.actionButtonContainer }>
						{ isProcessing ? (
							<ActivityIndicator size="small" color="#2563EB" />
						) : (
							<TouchableOpacity
								style={ [
									styles.actionButton,
									recording && styles.recordingButton
								] }
								onPress={ textInput.trim().length > 0 ? handleSendText : null }
								onPressIn={ textInput.trim().length === 0 ? startRecording : null }
								onPressOut={ textInput.trim().length === 0 ? stopRecording : null }
								disabled={ isProcessing }
							>
								{ textInput.trim().length > 0 ? (
									<Ionicons name="send" size={ 20 } color="white" />
								) : (
									<Ionicons name="mic" size={ 24 } color="white" />
								) }
							</TouchableOpacity>
						) }
					</View>
				</View>
			</KeyboardAvoidingView>
			<StatusBar barStyle="dark-content" backgroundColor="#F8F9FA" />
		</SafeAreaView>
	);
}

const styles = StyleSheet.create({
	container: {
		flex: 1,
		backgroundColor: '#F8F9FA'
	},
	header: {
		flexDirection: 'row',
		alignItems: 'center',
		justifyContent: 'space-between',
		paddingHorizontal: 16,
		paddingVertical: 12,
		borderBottomWidth: 1,
		borderBottomColor: 'rgba(255,255,255,0.8)',
		backgroundColor: 'rgba(255,255,255,0.6)',
	},
	headerButton: {
		width: 40,
		height: 40,
		borderRadius: 20,
		alignItems: 'center',
		justifyContent: 'center',
	},
	headerTitle: {
		fontFamily: 'Outfit_700Bold',
		fontSize: 20,
		color: '#2563EB',
		textShadowColor: 'rgba(37,99,235,0.2)',
		textShadowOffset: { width: 0, height: 0 },
		textShadowRadius: 10,
	},
	mainContent: {
		flex: 1,
		paddingHorizontal: 16,
		paddingTop: 24,
	},
	insightCard: {
		borderRadius: 16,
		padding: 20,
		borderWidth: 1,
		borderColor: 'rgba(255,255,255,0.8)',
		overflow: 'hidden',
		backgroundColor: 'rgba(255,255,255,0.6)',
		marginBottom: 32,
	},
	insightHeader: {
		flexDirection: 'row',
		alignItems: 'center',
		marginBottom: 8,
	},
	insightSubtitle: {
		fontFamily: 'Outfit_600SemiBold',
		fontSize: 12,
		color: '#7C3AED',
		marginLeft: 8,
		flex: 1,
	},
	insightText: {
		fontFamily: 'Outfit_300Light',
		fontSize: 18,
		color: '#0F172A',
		lineHeight: 24,
		marginBottom: 16,
	},
	insightActions: {
		flexDirection: 'row',
		gap: 12,
	},
	insightBtnPrimary: {
		flex: 1,
		flexDirection: 'row',
		alignItems: 'center',
		justifyContent: 'center',
		backgroundColor: '#2563EB',
		paddingVertical: 10,
		borderRadius: 8,
		gap: 8,
	},
	insightBtnPrimaryText: {
		fontFamily: 'Inter_500Medium',
		color: '#fff',
		fontSize: 14,
	},
	insightBtnSecondary: {
		flex: 1,
		alignItems: 'center',
		justifyContent: 'center',
		backgroundColor: '#fff',
		borderWidth: 1,
		borderColor: '#E2E8F0',
		paddingVertical: 10,
		borderRadius: 8,
	},
	insightBtnSecondaryText: {
		fontFamily: 'Inter_500Medium',
		color: '#475569',
		fontSize: 14,
	},
	pulseContainer: {
		flex: 1,
		alignItems: 'center',
		justifyContent: 'center',
	},
	pulseCircle: {
		position: 'absolute',
		width: 200,
		height: 200,
		borderRadius: 100,
		backgroundColor: 'rgba(37,99,235,0.1)',
	},
	pulseCircleInner: {
		position: 'absolute',
		width: 140,
		height: 140,
		borderRadius: 70,
		backgroundColor: 'rgba(124,58,237,0.1)',
	},
	centerMic: {
		width: 80,
		height: 80,
		borderRadius: 40,
		alignItems: 'center',
		justifyContent: 'center',
		shadowColor: '#2563EB',
		shadowOffset: { width: 0, height: 0 },
		shadowOpacity: 0.4,
		shadowRadius: 20,
		elevation: 10,
	},
	statusContainer: {
		alignItems: 'center',
		paddingBottom: 40,
	},
	statusLabel: {
		fontFamily: 'Inter_500Medium',
		fontSize: 12,
		color: '#94A3B8',
		letterSpacing: 1,
		marginBottom: 8,
	},
	statusText: {
		fontFamily: 'Outfit_300Light',
		fontSize: 24,
		color: '#0F172A',
		textAlign: 'center',
	},
	historyContainer: {
		flex: 1,
		paddingHorizontal: 16,
		paddingBottom: 16,
	},
	historyTitle: {
		fontFamily: 'Inter_600SemiBold',
		fontSize: 12,
		color: '#94A3B8',
		textTransform: 'uppercase',
		letterSpacing: 1,
		marginBottom: 12,
	},
	historyScroll: {
		flex: 1,
	},
	historyContent: {
		gap: 12,
	},
	historyItem: {
		flexDirection: 'row',
		backgroundColor: 'rgba(255,255,255,0.8)',
		padding: 12,
		borderRadius: 12,
		borderWidth: 1,
		borderColor: '#E2E8F0',
		alignItems: 'center',
		gap: 12,
	},
	historyItemUser: {
		borderLeftWidth: 3,
		borderLeftColor: '#E2E8F0',
	},
	historyItemAssistant: {
		borderLeftWidth: 3,
		borderLeftColor: '#2563EB',
	},
	historyIcon: {
		width: 32,
		height: 32,
		borderRadius: 16,
		alignItems: 'center',
		justifyContent: 'center',
	},
	historyIconUser: {
		backgroundColor: '#F1F5F9',
	},
	historyIconAssistant: {
		backgroundColor: 'rgba(37,99,235,0.1)',
	},
	historyTextContainer: {
		flex: 1,
	},
	historyRole: {
		fontFamily: 'Inter_500Medium',
		fontSize: 12,
		color: '#0F172A',
		marginBottom: 2,
	},
	historyMessage: {
		fontFamily: 'Inter_400Regular',
		fontSize: 13,
		color: '#475569',
	},
	bottomContainer: {
		paddingBottom: 80, // Tab bar height padding
	},
	chatContainer: {
		flex: 1,
		width: '100%'
	},
	chatContentContainer: {
		flexGrow: 1,
		paddingVertical: 20,
		paddingHorizontal: 15
	},
	messageBubble: {
		paddingVertical: 10,
		paddingHorizontal: 15,
		borderRadius: 20,
		marginBottom: 10,
		maxWidth: '80%'
	},
	userBubble: {
		backgroundColor: '#007AFF',
		alignSelf: 'flex-end'
	},
	assistantBubble: {
		backgroundColor: '#E5E5EA',
		alignSelf: 'flex-start'
	},
	userMessageText: {
		fontSize: 16,
		color: 'white'
	},
	assistantMessageText: {
		fontSize: 16,
		color: 'black'
	},
	typingBubble: {
		flexDirection: 'row',
		paddingVertical: 15,
		paddingHorizontal: 20,
	},
	typingDot: {
		width: 8,
		height: 8,
		borderRadius: 4,
		backgroundColor: '#666',
		marginHorizontal: 3,
	},
	suggestionsContainer: {
		paddingHorizontal: 10,
		paddingVertical: 8,
		borderTopWidth: 1,
		borderTopColor: '#e0e0e0',
		backgroundColor: '#fafafa',
	},
	suggestionChip: {
		backgroundColor: '#e3f2fd',
		paddingHorizontal: 16,
		paddingVertical: 8,
		borderRadius: 20,
		marginRight: 8,
		borderWidth: 1,
		borderColor: '#90caf9',
	},
	suggestionText: {
		color: '#1976d2',
		fontSize: 14,
	},
	quickActionsContainer: {
		paddingHorizontal: 10,
		paddingVertical: 7,
		backgroundColor: '#ffffff',
		borderTopWidth: 1,
		borderTopColor: '#e0e0e0',
		maxHeight: 50,
	},
	quickActionButton: {
		flexDirection: 'row',
		alignItems: 'center',
		backgroundColor: '#f5f5f5',
		paddingHorizontal: 10,
		paddingVertical: 6,
		borderRadius: 14,
		marginRight: 6,
		borderWidth: 1,
		borderColor: '#e0e0e0',
	},
	quickActionText: {
		color: '#007AFF',
		fontSize: 12,
		marginLeft: 4,
	},
	inputContainer: {
		flexDirection: 'row',
		alignItems: 'center',
		paddingHorizontal: 10,
		paddingVertical: 10,
		borderTopWidth: 1,
		borderColor: '#ddd',
		backgroundColor: '#ffffff',
	},
	textInput: {
		flex: 1,
		height: 40,
		backgroundColor: '#f0f2f5',
		borderRadius: 20,
		paddingHorizontal: 15,
		marginRight: 10,
		borderWidth: 1,
		borderColor: '#e0e0e0',
	},
	actionButtonContainer: {
		width: 40,
		height: 40,
		justifyContent: 'center',
		alignItems: 'center',
	},
	actionButton: {
		width: 40,
		height: 40,
		borderRadius: 20,
		backgroundColor: '#007AFF',
		justifyContent: 'center',
		alignItems: 'center',
	},
	recordingButton: {
		backgroundColor: '#FF3B30',
	},
});