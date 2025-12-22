"""
Text-to-Speech service using gTTS (cloud-friendly, no system dependencies)
Works on cloud platforms like Render, Railway, etc.
"""
from gtts import gTTS
import os

class TextToSpeech:
    def __init__(self, lang='en', slow=False):
        """
        Initialize TTS with language settings.
        
        Args:
            lang: Language code (default: 'en')
            slow: Speak slowly (default: False)
        """
        self.lang = lang
        self.slow = slow
    
    def speak(self, text):
        """
        Speak text (not implemented for cloud - use save_to_file instead).
        In cloud environments, audio playback isn't available.
        """
        print(f"[TTS] Text: {text}")
        print("[TTS] Note: Direct speech not available in cloud. Use save_to_file() instead.")
    
    def save_to_file(self, text, filename):
        """
        Save text as speech to an audio file.
        
        Args:
            text: Text to convert to speech
            filename: Output filename (supports .mp3, .wav)
        """
        try:
            # Create TTS object
            tts = gTTS(text=text, lang=self.lang, slow=self.slow)
            
            # Ensure directory exists
            os.makedirs(os.path.dirname(filename) if os.path.dirname(filename) else '.', exist_ok=True)
            
            # Save to file
            tts.save(filename)
            
            print(f"[TTS] Saved audio to: {filename}")
            
        except Exception as e:
            print(f"[TTS] Error saving audio: {e}")
            raise

# Shared instance
tts_engine = TextToSpeech()