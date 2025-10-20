import { Audio } from "expo-av";
import { useEffect, useState, useRef, useContext } from "react";
import { StatusBar, StyleSheet, Text, TouchableOpacity, View, ScrollView, ActivityIndicator, KeyboardAvoidingView, Platform, TextInput } from "react-native";
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from "@expo/vector-icons";
import { AppContext } from "../contexts/AppContext";

export default function ChatScreen() {
	const { serverIP } = useContext(AppContext);
	const [recording, setRecording] = useState(null);
	const [permissionResponse, requestPermission] = Audio.usePermissions();
	const [isProcessing, setIsProcessing] = useState(false);
	const [chatMessages, setChatMessages] = useState([
		{ role: 'assistant', content: 'Hello! Press the button to speak.' }
	])
	const [statusMessage, setStatusMessage] = useState('Ready');
	const [conversationHistory, setConversationHistory] = useState([]);
	const [textInput, setTextInput] = useState('');

	// A ref to control the ScrollView for auto-scrolling
	const scrollViewRef = useRef();

	// Use computer IP
	// const SERVER_IP = process.env.EXPO_PUBLIC_SERVER_IP;
	const TRANSCRIBE_URL = `http://${serverIP}:8000/transcribe`;
	const CHAT_URL = `http://${serverIP}:8000/chat`;

	useEffect(() => {
		if (!permissionResponse?.granted) {
			requestPermission();
		}
	}, []);

	// --- Helper to add a message to the permanent chat log ---
	const addChatMessage = (role, content) => {
		setChatMessages(prevMessages => [...prevMessages, { role, content }]);
	}

	// --- Recording Logic ---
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

	// --- Stop, Transcribe, Chat Logic ---
	async function stopRecording() {
		if (!recording) return;

		setIsProcessing(true);
		setStatusMessage("Transcribing...");
		setRecording(undefined);
		await recording.stopAndUnloadAsync();
		await Audio.setAudioModeAsync({ allowsRecordingIOS: false })
		const uri = recording.getURI();

		// 1. Send audio to the /transcribe endpoint
		const formData = new FormData();
		formData.append("audio_file", {
			uri: uri,
			name: "audio.m4a",
			type: "audio/m4a",
		})

		try {
			console.log("TRANSCRIBE: sending audio to", TRANSCRIBE_URL, " (SERVER_IP:", serverIP, ")");
			if (!serverIP) {
				setStatusMessage("Server IP not set (EXPO_PUBLIC_SERVER_IP).");
				setIsProcessing(false);
				return;
			}
			// 1. Transcribe audio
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
				setStatusMessage('No speech detected, Please try again.')
				setIsProcessing(false);
				return;
			}
			addChatMessage('user', userText);

			// 2. Chat with assistant
			setStatusMessage('Assistant is thinking...')
			const chatPayload = {
				message: userText,
				history: conversationHistory,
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

			addChatMessage('assistant', assistantResponse);
			setConversationHistory(chatData.history);

			// New Audio playback logic
			if (audioUrl) {
				// construct full URL
				const fullAudioUrl = `http://${serverIP}:8000${audioUrl}`;
				const { sound } = await Audio.Sound.createAsync(
					{ uri: fullAudioUrl },
				)
				await sound.playAsync(); // play sound from the server
			}

			setStatusMessage('Ready');
		}
		catch (error) {
			console.error('Error during communication with server:', error);
			addChatMessage('assistant', 'Sorry, I had an error connecting. Please try again.');
			setStatusMessage("Error: Could not connect to server.");
		} finally {
			setIsProcessing(false);
		}
	}

	// --- Handle Text Input Submission ---
	async function handleSendText() {
		if (textInput.trim() === '') return;

		const userText = textInput;
		addChatMessage('user', userText);
		setTextInput('');
		setIsProcessing(true);
		setStatusMessage('Assistant is thinking...');

		try {
			const chatPayload = {
				message: userText,
				history: conversationHistory,
			};
			const chatResponse = await fetch(CHAT_URL, {
				method: "POST",
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify(chatPayload),
			});
			const chatData = await chatResponse.json();

			const assistantResponse = chatData.response;
			const audioUrl = chatData.audio_url;

			addChatMessage('assistant', assistantResponse);
			setConversationHistory(chatData.history);
			setStatusMessage('Ready');

			if (audioUrl) {
				const fullAudioUrl = `http://${serverIP}:8000${audioUrl}`;
				const { sound } = await Audio.Sound.createAsync(
					{ uri: fullAudioUrl },
				)
				await sound.playAsync(); // play sound from the server
			}
		} catch (error) {
			console.error('Error during communication with server:', error);
			addChatMessage('assistant', 'Sorry, I had an error connecting. Please try again.');
			setStatusMessage("Error: Could not connect to server.");
		} finally {
			setIsProcessing(false);
		}
	}

	return (
		<SafeAreaView style={ styles.container }>
			<KeyboardAvoidingView
				behavior={ Platform.OS === "ios" ? "padding" : "height" }
				style={ styles.keyboardAvoidingView }
				keyboardVerticalOffset={ Platform.OS === "ios" ? 0 : -100 }
			>

				<ScrollView
					ref={ scrollViewRef }
					style={ styles.chatContainer }
					contentContainerStyle={ styles.chatContentContainer }
					onContentSizeChange={ () => scrollViewRef.current.scrollToEnd({ animated: true }) }
				>
					{ chatMessages.map((msg, index) => (
						<View key={ index } style={ [
							styles.messageBubble,
							msg.role === 'user' ? styles.userBubble : styles.assistantBubble,
						] }>
							<Text style={
								msg.role === 'user' ? styles.userMessageText : styles.assistantMessageText
							}>{ msg.content }</Text>
						</View>
					)) }
				</ScrollView>

				<View style={ styles.inputContainer }>
					<View style={ styles.textInputRow }>
						<TextInput
							style={ styles.textInput }
							value={ textInput }
							onChangeText={ setTextInput }
							placeholder="Type your message..."
							placeholderTextColor="#999"
							editable={ !isProcessing }
						/>
						<TouchableOpacity
							style={ [styles.sendButton, (isProcessing || textInput.trim() === '') && styles.disabledButton] }
							onPress={ handleSendText }
							disabled={ isProcessing || textInput.trim() === '' }
						>
							<Ionicons name="send" size={ 20 } color="white" />
						</TouchableOpacity>
					</View>

					<View style={ styles.statusContainer }>
						{
							isProcessing ? (
								<ActivityIndicator size='small' color='#007AFF' />
							) : (<Text style={ styles.statusText }>{ statusMessage }</Text>)
						}
					</View>
					<TouchableOpacity
						style={ [
							styles.recordButton,
							isProcessing && styles.disabledButton
						] }
						onPressIn={ startRecording }
						onPressOut={ stopRecording }
						disabled={ isProcessing }
					>
						<Text style={ styles.buttonText }>{ recording ? "..." : 'Hold to Speak' }</Text>
					</TouchableOpacity>
				</View>
				<StatusBar style="auto" />
			</KeyboardAvoidingView>
		</SafeAreaView >
	);
}

// --- Styles ---
const styles = StyleSheet.create({
	container: {
		flex: 1,
		backgroundColor: '#f0f2f5',
	},
	keyboardAvoidingView: {
		flex: 1,
	},
	chatContainer: {
		width: '100%',
		flex: 1,
	},
	chatContentContainer: {
		paddingVertical: 20,
		paddingHorizontal: 15,
	},
	messageBubble: {
		paddingVertical: 10,
		paddingHorizontal: 15,
		borderRadius: 20,
		marginBottom: 10,
		maxWidth: '80%',
	},
	userBubble: {
		backgroundColor: '#007AFF',
		alignSelf: 'flex-end',
	},
	assistantBubble: {
		backgroundColor: '#E5E5EA',
		alignSelf: 'flex-start',
	},
	userMessageText: {
		fontSize: 16,
		color: 'white',
	},
	assistantMessageText: {
		fontSize: 16,
		color: 'black',
	},
	inputContainer: {
		alignItems: 'center',
		paddingBottom: 20,
		borderTopWidth: 1,
		borderColor: '#ddd',
		backgroundColor: '#f0f2f5',
	},
	textInputRow: {
		flexDirection: 'row',
		alignItems: 'center',
		width: '100%',
		paddingHorizontal: 15,
		paddingTop: 10,
		paddingBottom: 5,
	},
	textInput: {
		flex: 1,
		height: 40,
		backgroundColor: 'white',
		borderRadius: 20,
		paddingHorizontal: 15,
		marginRight: 10,
		borderWidth: 1,
		borderColor: '#ccc',
	},
	sendButton: {
		width: 40,
		height: 40,
		borderRadius: 20,
		backgroundColor: '#007AFF',
		justifyContent: 'center',
		alignItems: 'center',
	},
	statusContainer: {
		height: 30,
		justifyContent: 'center',
		alignItems: 'center',
		marginBottom: 5,
		paddingTop: 5,
	},
	statusText: {
		fontSize: 14,
		color: '#666',
	},
	recordButton: {
		width: 100,
		height: 100,
		borderRadius: 50,
		backgroundColor: '#007AFF',
		justifyContent: 'center',
		alignItems: 'center',
		elevation: 5, shadowColor: '#000', shadowOffset: { width: 0, height: 2 },
		shadowOpacity: 0.25, shadowRadius: 3.84,
	},
	disabledButton: {
		backgroundColor: '#b5b5b5',
	},
	buttonText: {
		color: '#fff',
		fontSize: 16,
		fontWeight: 'bold',
		textAlign: 'center',
	},
});