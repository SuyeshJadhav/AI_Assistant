"""
Tests for LLM and Transcription providers.
"""
import pytest


class TestMockLLMProvider:
    """Test mock LLM provider."""
    
    def test_mock_provider_returns_response(self):
        """Test that mock provider returns a response."""
        from services.llm_providers import MockProvider
        
        provider = MockProvider()
        messages = [{"role": "user", "content": "Hello, world!"}]
        response = provider.chat(messages)
        
        assert "[MOCK" in response
        assert "Hello, world!" in response
    
    def test_mock_provider_handles_empty_messages(self):
        """Test mock provider with empty messages."""
        from services.llm_providers import MockProvider
        
        provider = MockProvider()
        response = provider.chat([])
        
        assert "[MOCK" in response


class TestMockTranscriptionProvider:
    """Test mock transcription provider."""
    
    def test_mock_provider_returns_transcription(self):
        """Test that mock provider returns a transcription."""
        from services.transcription_providers import MockTranscriptionProvider
        
        provider = MockTranscriptionProvider()
        result = provider.transcribe("fake_path.wav")
        
        assert "[MOCK" in result
        assert provider.is_available == True
    

class TestDisabledTranscriptionProvider:
    """Test disabled transcription provider."""
    
    def test_disabled_provider_not_available(self):
        """Test that disabled provider reports unavailable."""
        from services.transcription_providers import DisabledTranscriptionProvider
        
        provider = DisabledTranscriptionProvider()
        
        assert provider.is_available == False
        result = provider.transcribe("fake_path.wav")
        assert "[DISABLED]" in result


class TestProviderFactory:
    """Test provider factory functions."""
    
    def test_llm_provider_factory_mock(self, monkeypatch):
        """Test LLM provider factory returns mock provider."""
        import config
        from services import llm_providers
        
        llm_providers.reset_provider()
        monkeypatch.setattr(config, 'LLM_PROVIDER', 'mock')
        
        provider = llm_providers.get_llm_provider()
        assert isinstance(provider, llm_providers.MockProvider)
        
        llm_providers.reset_provider()
    
    def test_transcription_provider_factory_disabled(self, monkeypatch):
        """Test transcription provider factory returns disabled provider."""
        import config
        from services import transcription_providers
        
        transcription_providers.reset_provider()
        monkeypatch.setattr(config, 'TRANSCRIPTION_PROVIDER', 'disabled')
        
        provider = transcription_providers.get_transcription_provider()
        assert isinstance(provider, transcription_providers.DisabledTranscriptionProvider)
        
        transcription_providers.reset_provider()
