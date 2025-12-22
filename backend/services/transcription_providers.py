"""
Transcription Provider - Disabled for cloud deployment.
Voice features are not available on Render free tier.
"""
from typing import Optional
import config
from utils.logger import server_logger as logger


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
_provider_instance: Optional[DisabledTranscriptionProvider] = None


def get_transcription_provider():
    """Get or create the transcription provider singleton."""
    global _provider_instance
    
    if _provider_instance is not None:
        return _provider_instance
    
    provider_name = config.TRANSCRIPTION_PROVIDER.lower()
    
    if provider_name == 'mock':
        logger.info("[Transcription] Using mock provider")
        _provider_instance = MockTranscriptionProvider()
    else:
        logger.info("[Transcription] Voice disabled for cloud deployment")
        _provider_instance = DisabledTranscriptionProvider()
    
    return _provider_instance


def is_transcription_available() -> bool:
    """Check if transcription is available."""
    return get_transcription_provider().is_available


def reset_provider():
    """Reset the provider singleton (for testing)."""
    global _provider_instance
    _provider_instance = None
