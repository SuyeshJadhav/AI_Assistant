import { Audio } from "expo-av";
import { useEffect, useState, useRef, use } from "react";
import { StatusBar, StyleSheet, Text, TouchableOpacity, View, ScrollView } from "react-native";
import * as Speech from 'expo-speech';

export default function App() {
  const [recording, setRecording] = useState(null);
  const [permissionResponse, requestPermission] = Audio.usePermissions();
  const [status, setStatus] = useState("Press to Record");
  const [isProcessing, setIsProcessing] = useState(false);
  const [messages, setMessages] = useState([
    { role: 'assistant', content: 'Hello! Press the button to speak.' }
  ])
  const [conversationHistory, setConversationHistory] = useState([]);

  // A ref to control the ScrollView for auto-scrolling
  const scrollViewRef = useRef();

  // Use computer IP
  const SERVER_IP = process.env.EXPO_PUBLIC_SERVER_IP;
  const TRANSCRIBE_URL = `http://${SERVER_IP}:8000/transcribe`;
  const CHAT_URL = `http://${SERVER_IP}:8000/chat`;

  useEffect(() => {
    if (!permissionResponse?.granted) {
      requestPermission();
    }
  }, []);

  // --- Helper  to add a new message and scroll
  const addMessage = (role, content) => {
    setMessages(prevMessages => [...prevMessages, { role, content }]);
  }

  // --- Recording Logic ---
  async function startRecording() {
    try {
      if (!permissionResponse?.granted) {
        addMessage('status', 'Microphone permission not granted.');
        await requestPermission();
        return;
      }

      await Audio.setAudioModeAsync({
        allowsRecordingIOS: true,
        playsInSilentModeIOS: true,
      });

      const { recording } = await Audio.Recording.createAsync(
        Audio.RECORDING_OPTIONS_PRESET_HIGH_QUALITY
      );
      setRecording(recording);
    } catch (err) {
      console.error("Failed to start recording", err);
      addMessage('status', 'Failed to start recording.');
    }
  }

  // --- Stop, Transcribe, Chat Logic ---
  async function stopRecording() {
    if (!recording) return;

    setIsProcessing(true);
    addMessage('status', "Stopped recording. Transcribing...");
    setRecording(undefined);
    await recording.stopAndUnloadAsync();
    await Audio.setAudioModeAsync({ allowsRecordingIOS: false })
    const uri = recording.getURI();

    addMessage('status', 'Transcribing...');
    // 1. Send audio to the /transcribe endpoint
    const formData = new FormData();
    formData.append("audio_file", {
      uri: uri,
      name: "audio.m4a",
      type: "audio/m4a",
    })

    try {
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
        setStatus("No speech detected. Please try again.");
        return;
      }
      addMessage('user', userText);

      setStatus(`You said: ${userText}`)

      addMessage('status', 'Assistant is thinking...')
      // 2. Send transcription to the /chat endpoint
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
      addMessage('assistant', assistantResponse);
      setStatus(assistantResponse);
      setConversationHistory(chatData.history);

      Speech.speak(assistantResponse);
    }
    catch (error) {
      console.error('Error during communication with server:', error);
      setStatus("Error: Could not connect to server.");
      addMessage('status', "Error: Could not connect to server.");
    } finally {
      setIsProcessing(false);
      // Remove status messages after processing
      setMessages(prevMessages => prevMessages.filter(msg => msg.role !== 'status'));
    }
  }

  return (
    <View style={ styles.container }>
      <ScrollView ref={ scrollViewRef } style={ styles.chatContainer } contentContainerStyle={ { paddingVertical: 10 } } onContentSizeChange={ () => scrollViewRef.current.scrollToEnd({ animated: true }) }>
        { messages.map((msg, index) => (
          <View key={ index } style={ [
            styles.messageBubble,
            msg.role === 'user' ? styles.userBubble :
              msg.role === 'assistant' ? styles.assistantBubble :
                styles.statusBubble
          ] }>
            <Text style={ styles.messageText }>{ msg.content }</Text>
          </View>
        )) }
      </ScrollView>
      <TouchableOpacity
        style={ [
          styles.recordButton,
          isProcessing && styles.disabledButton
        ] }
        onPressIn={ startRecording }
        onPressOut={ stopRecording }
        disabled={ isProcessing }
      >
        <Text style={ styles.buttonText }>{ isProcessing ? "..." : 'Hold to Speak' }</Text>
      </TouchableOpacity>
      <StatusBar style="auto" />
    </View >
  );
}

// --- Styles ---
const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#fff',
    alignItems: 'center',
    justifyContent: 'center',
    padding: 20,
  },
  chatContainer: {
    width: '100%',
    flex: 1,
    paddingHorizontal: 10,
    marginTop: 50
  },
  messageBubble: {
    padding: 12,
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
  statusBubble: {
    backgroundColor: '#FFD700',
    alignSelf: 'center',
  },
  messageText: {
    color: 'black',
    fontSize: 16,
  },
  recordButton: {
    width: 120,
    height: 120,
    borderRadius: 60,
    backgroundColor: '#007AFF',
    justifyContent: 'center',
    alignItems: 'center',
    marginVertical: 20,
  },
  disabledButton: {
    backgroundColor: '#999',
  },
  buttonText: {
    color: '#fff',
    fontSize: 18,
    fontWeight: 'bold',
  },
});