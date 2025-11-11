import sounddevice as sd
import numpy as np
from faster_whisper import WhisperModel

# --- Configuration ---
MODEL_SIZE = "base"		# "base", "small", "medium", "large-v3"
RECORD_SECONDS = 5		# Duration of recording in seconds
SAMPLE_RATE = 16000		# Whiaper expects 16kHz audio

def main():
    """Main function to record and transcribe audio."""
    print("Loading Whisper model...")
    # Load the model once
    model = WhisperModel(MODEL_SIZE, device="cpu", compute_type="int8")
    print(f"Model '{MODEL_SIZE}' loaded.")
    
    try:
        # --- Record Audio ---
        print(f"\nRecording for {RECORD_SECONDS} seconds... Speak now!")
        
        # sd.rec() records audio and return a NumPy array
        # It runs in the background, so the scipt continues immediately.
        recording = sd.rec(int(RECORD_SECONDS * SAMPLE_RATE), samplerate=SAMPLE_RATE,  channels=1)
        
        # sd.wait() pauses the script until the reording is finished
        sd.wait()
        
        print("Recording finished.")
        
        # --- Transcribe Audio ---
        print("Transcribing audio...")
        
        # The audio data is a numpy array. We convert it to a float32 format,
		# which is what the model expects. np.squeeze() removes unecessary dimensions.
        audio_data = np.squeeze(recording).astype(np.float32)
        
        # The transcribe method return an iterator of text "segments"
        segments, info = model.transcribe(audio_data, language="en")
        
        # We join the text from all segments to get the full transcription
        full_text = "".join(segment.text for segment in segments)
        
        print(f"\nWhisper thinks you said: {full_text.strip()}")
    
    except KeyboardInterrupt:
        print("\nStopping...")
    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    main()