"""
Transcription Provider - Disabled for cloud deployment.
Voice features are not available on Render free tier.
"""
from typing import Optional
import config
from utils.logger import server_logger as logger


class LocalTranscriptionProvider:
    """Local Whisper provider using faster-whisper."""
    
    def __init__(self):
        try:
            from faster_whisper import WhisperModel
            import os
            # Use small model for speed/accuracy balance on CPU/GPU
            model_size = config.WHISPER_MODEL_SIZE
            device = config.WHISPER_DEVICE
            compute_type = config.WHISPER_COMPUTE_TYPE
            
            logger.info(f"[Transcription] Loading {model_size} model on {device} ({compute_type})...")
            self.model = WhisperModel(model_size, device=device, compute_type=compute_type)
            logger.info("[Transcription] Local model loaded successfully")
            self._is_available = True
        except ImportError:
            logger.error("[Transcription] faster-whisper not installed. Run: pip install faster-whisper")
            self._is_available = False
        except Exception as e:
            logger.error(f"[Transcription] Failed to load local model: {e}")
            self._is_available = False

    @property
    def is_available(self) -> bool:
        return self._is_available
        
    def transcribe(self, audio_path: str) -> str:
        if not self.is_available:
            return "[ERROR] Transcription model not loaded."
            
        try:
            segments, info = self.model.transcribe(audio_path, beam_size=5)
            # Combine segments
            text = " ".join([segment.text for segment in segments]).strip()
            logger.debug(f"[Transcription] Result: {text[:50]}...")
            return text
        except Exception as e:
            logger.error(f"[Transcription] Error: {e}")
            return f"[ERROR] Transcription failed: {str(e)}"


class DisabledTranscriptionProvider:
    """Provider indicating transcription is disabled."""
    
    @property
    def is_available(self) -> bool:
        return False
    
    def transcribe(self, audio_path: str) -> str:
        return "[DISABLED] Voice transcription is not available. Use /chat for text interaction."


class MockTranscriptionProvider:
    """Mock provider for testing."""
    
    @property
    def is_available(self) -> bool:
        return True
    
    def transcribe(self, audio_path: str) -> str:
        logger.debug("[Mock] Returning simulated transcription")
        return "[MOCK TRANSCRIPTION] Hello, this is a test message."


# Provider singleton
_provider_instance = None


def get_transcription_provider():
    """Get or create the transcription provider singleton."""
    global _provider_instance
    
    if _provider_instance is not None:
        return _provider_instance
    
    provider_name = config.TRANSCRIPTION_PROVIDER.lower()
    
    if provider_name == 'mock':
        logger.info("[Transcription] Using mock provider")
        _provider_instance = MockTranscriptionProvider()
    elif provider_name == 'local':
        logger.info("[Transcription] Using Local provider (faster-whisper)")
        _provider_instance = LocalTranscriptionProvider()
    else:
        logger.info(f"[Transcription] Provider '{provider_name}' not found/supported, disabling.")
        _provider_instance = DisabledTranscriptionProvider()
    
    return _provider_instance


def is_transcription_available() -> bool:
    """Check if transcription is available."""
    return get_transcription_provider().is_available


def reset_provider():
    """Reset the provider singleton (for testing)."""
    global _provider_instance
    _provider_instance = None
