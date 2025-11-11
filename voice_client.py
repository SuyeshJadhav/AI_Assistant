import requests
import sounddevice as sd
import numpy as np
from faster_whisper import WhisperModel
import time
from archive.helper import tts_engine

# --- Configuration ---
MODEL_SIZE = "base"		# "base", "small", "medium", "large-v3"
SERVER_URL = "http://127.0.0.1:8000/chat"
SAMPLE_RATE = 16000		# Whisper expects 16kHz audio
# A simple energy-based threshold for silence detection.
SILENCE_THRESHOLD = 5
# How long to wait (in seconds) after silence is detected before stopping the recording.
SILENCE_DURATION = 2

def main():
    """Main function for the voice client."""
    print("Loading Whisper model...")
    model = WhisperModel(MODEL_SIZE, device="cuda", compute_type="int8_float16")
    print(f"Model '{MODEL_SIZE}' loaded.")
    
    # This list will manage our converstation history (the "backpack").
    conversation_history = []
    
    print("\nAssistant is ready. Speak when you see 'Listening...'\n")
    
    while True:
        try:
            # --- Listen for Speech ---
            print("Listening...")
            
            # This function will record audio until a period of silence is detected.
            audio_data = listen_for_speech()
            
            # --- Transcribe Audio ---
            print("Transcribing audio...")
            # Squeeze the audio data from shape (N, 1) to (N,) before transcribing
            segments, _ = model.transcribe(np.squeeze(audio_data), language="en")
            user_text = "".join(segment.text for segment in segments).strip()
            
            if not user_text:
                print("No speech detected\n")
                continue
            
            print(f"You said: {user_text}")
            
            # --- Send to Server ---
            payload = {
				"message": user_text,
				"history": conversation_history
			}
            response = requests.post(SERVER_URL, json=payload)
            response_data = response.json()
            
            assistant_response = response_data['response']
            conversation_history = response_data['history']
                        
            print(f"Assistant: {assistant_response}")
            tts_engine.speak(assistant_response)
        
        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
        except Exception as e:
            print(f"An error occurred: {e}")

def listen_for_speech():
    """Records audio from the microphone until a period of silence is detected."""
    recording = []
    is_speaking = False
    last_speech_time = time.time()
    
    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype='float32') as stream:
        while True:
            # Read a chunk of audio from the microphone
            frame, overflowed = stream.read(1024)
            # Calculate the volume (energy) of the audio chunk
            energy = np.sum(frame**2) 
            
            # print(f"Current energy: {energy:.2f}")   
            is_currently_loud = energy > SILENCE_THRESHOLD
            
            if not is_speaking and is_currently_loud:
                # Start of speech detected
                print("Speech detected, recording...")
                is_speaking = True  
            
            if is_speaking:
                # Once we start, record every frame
                recording.append(frame)
                
                if is_currently_loud:
                    # If speech continues, reset the silence timer
                    last_speech_time = time.time()
                
                else:
                    # If silence is detected, check if it's been long enough to stop
                    if time.time() - last_speech_time > SILENCE_DURATION:
                        print("Silence detected, stopping recording.")
                        break
                    
    # Combine all the recoreded chunks into one long audio clip
    return np.concatenate(recording, axis=0) if recording else np.array([], dtype=np.float32)

if __name__ == "__main__":
	main()
      