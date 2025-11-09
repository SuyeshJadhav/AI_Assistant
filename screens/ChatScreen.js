// screens/ChatScreen.js
import { Audio } from "expo-av";
import { useEffect, useState, useRef, useContext } from "react";
import {
	StatusBar, StyleSheet, Text, TouchableOpacity, View,
	ScrollView, ActivityIndicator, KeyboardAvoidingView,
	Platform, TextInput, Animated
} from "react-native";
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from "@expo/vector-icons";
import { AppContext } from "../contexts/AppContext";
import { useBottomTabBarHeight } from "@react-navigation/bottom-tabs";

export default function ChatScreen() {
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
	const tabBarHeight = useBottomTabBarHeight();

	const scrollViewRef = useRef();
	const typingDots = useRef(new Animated.Value(0)).current;

	const TRANSCRIBE_URL = `http://${serverIP}:8000/transcribe`;
	const CHAT_URL = `http://${serverIP}:8000/chat`;

	useEffect(() => {
		if (!permissionResponse?.granted) {
			requestPermission();
		}
	}, []);

	useEffect(() => {
		if (scrollViewRef.current) {
			scrollViewRef.current.scrollToEnd({ animated: true });
		}
	}, [chatMessages, typingIndicator]);

	// Animated typing indicator
	useEffect(() => {
		if (typingIndicator) {
			Animated.loop(
				Animated.sequence([
					Animated.timing(typingDots, {
						toValue: 1,
						duration: 500,
						useNativeDriver: true,
					}),
					Animated.timing(typingDots, {
						toValue: 0,
						duration: 500,
						useNativeDriver: true,
					}),
				])
			).start();
		} else {
			typingDots.setValue(0);
		}
	}, [typingIndicator]);

	const addChatMessage = (role, content, suggestions = []) => {
		setChatMessages(prevMessages => [...prevMessages, { role, content }]);
		if (suggestions && suggestions.length > 0) {
			setSuggestions(suggestions);
		} else {
			setSuggestions([]);
		}
	};

	// Smart text suggestions based on context
	const getQuickActions = () => {
		const lastMessage = chatMessages[chatMessages.length - 1];
		const lastContent = lastMessage?.content.toLowerCase() || '';

		const actions = [];

		// Context-aware suggestions
		if (lastContent.includes('remind') || lastContent.includes('task')) {
			actions.push({ icon: 'list', text: 'View To-Dos', action: 'view_todos' });
		}

		if (lastContent.includes('location') || lastContent.includes('place')) {
			actions.push({ icon: 'location', text: 'Add Location Reminder', action: 'location_reminder' });
		}

		// Always available actions
		actions.push(
			{ icon: 'time', text: "What's on my schedule?", action: 'check_schedule' },
			{ icon: 'person', text: 'Tell me about myself', action: 'profile_info' },
		);

		return actions;
	};

	async function startRecording() {
		try {
			if (!permissionResponse?.granted) {
				setStatusMessage('Microphone permission needed.');
				await requestPermission();
				return;
			}

			await Audio.setAudioModeAsync({
				allowsRecordingIOS: true,
				playsInSilentModeIOS: true,
			});

			const { recording } = await Audio.Recording.createAsync(
				Audio.RecordingOptionsPresets.HIGH_QUALITY
			);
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
		formData.append("audio_file", {
			uri: uri,
			name: "audio.m4a",
			type: "audio/m4a",
		});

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
				headers: {
					"Content-Type": "multipart/form-data",
				},
			});
			const transcribeData = await transcribeResponse.json();
			const userText = transcribeData.transcription;

			if (!userText) {
				setStatusMessage('No speech detected. Please try again.');
				setIsProcessing(false);
				setTypingIndicator(false);
				return;
			}
			addChatMessage('user', userText);

			setStatusMessage('Assistant is thinking...');
			const chatPayload = {
				message: userText,
				history: conversationHistory,
				source: "voice",
				home_location: homeLocation,
				request_suggestions: true, // New flag
			};

			const chatResponse = await fetch(CHAT_URL, {
				method: "POST",
				headers: {
					"Content-Type": "application/json",
				},
				body: JSON.stringify(chatPayload),
			});

			const chatData = await chatResponse.json();
			const assistantResponse = chatData.response;
			const audioUrl = chatData.audio_url;
			const contextSuggestions = chatData.suggestions || [];

			setTypingIndicator(false);
			addChatMessage('assistant', assistantResponse, contextSuggestions);
			setConversationHistory(chatData.history);

			if (audioUrl) {
				const fullAudioUrl = `http://${serverIP}:8000${audioUrl}`;
				const { sound } = await Audio.Sound.createAsync({ uri: fullAudioUrl });
				await sound.playAsync();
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
			const chatPayload = {
				message: userText,
				history: conversationHistory,
				source: "text",
				home_location: homeLocation,
				request_suggestions: true,
			};
			const chatResponse = await fetch(CHAT_URL, {
				method: "POST",
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify(chatPayload),
			});
			const chatData = await chatResponse.json();

			const assistantResponse = chatData.response;
			const contextSuggestions = chatData.suggestions || [];

			setTypingIndicator(false);
			addChatMessage('assistant', assistantResponse, contextSuggestions);
			setConversationHistory(chatData.history);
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

	const handleSuggestionTap = (suggestion) => {
		setTextInput(suggestion);
	};

	const handleQuickAction = (action) => {
		switch (action) {
			case 'view_todos':
				// This would navigate, but we'll just send a message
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
			<KeyboardAvoidingView
				style={ { flex: 1 } }
				behavior={ Platform.OS === "ios" ? "padding" : undefined }
				keyboardVerticalOffset={ Platform.OS === "ios" ? tabBarHeight : 0 }
			>
				<ScrollView
					ref={ scrollViewRef }
					style={ styles.chatContainer }
					contentContainerStyle={ styles.chatContentContainer }
					keyboardShouldPersistTaps="handled"
				>
					{ chatMessages.map((msg, index) => (
						<View key={ index } style={ [
							styles.messageBubble,
							msg.role === 'user' ? styles.userBubble : styles.assistantBubble
						] }>
							<Text style={
								msg.role === 'user' ? styles.userMessageText : styles.assistantMessageText
							}>{ msg.content }</Text>
						</View>
					)) }

					{ typingIndicator && (
						<View style={ [styles.messageBubble, styles.assistantBubble, styles.typingBubble] }>
							<Animated.View style={ [styles.typingDot, { opacity: typingDots }] } />
							<Animated.View style={ [styles.typingDot, { opacity: typingDots }] } />
							<Animated.View style={ [styles.typingDot, { opacity: typingDots }] } />
						</View>
					) }
				</ScrollView>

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

				{/* Quick Actions */ }
				<ScrollView
					horizontal
					style={ styles.quickActionsContainer }
					showsHorizontalScrollIndicator={ false }
				>
					{ getQuickActions().map((action, index) => (
						<TouchableOpacity
							key={ index }
							style={ styles.quickActionButton }
							onPress={ () => handleQuickAction(action.action) }
						>
							<Ionicons name={ action.icon } size={ 16 } color="#007AFF" />
							<Text style={ styles.quickActionText }>{ action.text }</Text>
						</TouchableOpacity>
					)) }
				</ScrollView>

				<View style={ styles.inputContainer }>
					<TextInput
						multiline
						style={ styles.textInput }
						value={ textInput }
						onChangeText={ setTextInput }
						placeholder={ recording ? "Recording..." : "Type or hold mic..." }
						placeholderTextColor="#999"
						editable={ !isProcessing && !recording }
					/>
					<View style={ styles.actionButtonContainer }>
						{ isProcessing ? (
							<ActivityIndicator size="small" color="#007AFF" />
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
			<StatusBar style="auto" />
		</SafeAreaView>
	);
}

const styles = StyleSheet.create({
	container: {
		flex: 1,
		backgroundColor: '#f0f2f5'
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
		paddingVertical: 8,
		backgroundColor: '#ffffff',
		borderTopWidth: 1,
		borderTopColor: '#e0e0e0',
	},
	quickActionButton: {
		flexDirection: 'row',
		alignItems: 'center',
		backgroundColor: '#f5f5f5',
		paddingHorizontal: 12,
		paddingVertical: 8,
		borderRadius: 16,
		marginRight: 8,
		borderWidth: 1,
		borderColor: '#e0e0e0',
	},
	quickActionText: {
		color: '#007AFF',
		fontSize: 13,
		marginLeft: 6,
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