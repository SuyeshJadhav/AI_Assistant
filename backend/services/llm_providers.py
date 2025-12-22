"""
LLM Provider - Groq Cloud Provider.
Uses Groq for fast, free-tier LLM inference.
"""
from typing import List, Dict, Optional
import config
from utils.logger import server_logger as logger


class OllamaProvider:
    """Ollama local provider - free, private, offline."""
    
    def __init__(self, base_url: str = "http://localhost:11434"):
        self.base_url = base_url
        import requests
        try:
            # Simple ping to check if Ollama is running
            requests.get(f"{self.base_url}/api/tags")
            logger.info(f"[Ollama] Connected to {self.base_url}")
        except Exception as e:
            logger.warning(f"[Ollama] Could not connect to {self.base_url}. Is Ollama running? Error: {e}")

    def chat(self, messages: List[Dict], model: Optional[str] = None) -> str:
        if not model:
            model = config.DEFAULT_LLM_MODEL
            
        logger.debug(f"[Ollama] Calling model: {model}")
        
        # Ollama API expects 'model' and 'messages'
        payload = {
            "model": model,
            "messages": messages,
            "stream": False
        }
        
        try:
            import requests
            response = requests.post(f"{self.base_url}/api/chat", json=payload)
            response.raise_for_status()
            
            result = response.json()
            return result.get("message", {}).get("content", "")
            
        except Exception as e:
            logger.error(f"[Ollama] Error calling API: {e}")
            return f"Error: {str(e)}"


class MockProvider:
    """Mock provider for testing without API keys."""
    
    def chat(self, messages: List[Dict], model: Optional[str] = None) -> str:
        logger.debug("[Mock] Returning simulated response")
        last_message = messages[-1]['content'] if messages else ""
        return f"[MOCK RESPONSE] Acknowledged: '{last_message[:50]}...'" if len(last_message) > 50 else f"[MOCK RESPONSE] Acknowledged: '{last_message}'"


# Provider singleton
_provider_instance = None


def get_llm_provider():
    """Get or create the LLM provider singleton."""
    global _provider_instance
    
    if _provider_instance is not None:
        return _provider_instance
    
    provider_name = config.LLM_PROVIDER.lower()
    
    if provider_name == 'mock':
        logger.info("[LLM] Using mock provider")
        _provider_instance = MockProvider()
    else:
        # Default to Ollama for local setups
        logger.info("[LLM] Using Ollama provider")
        _provider_instance = OllamaProvider()
    
    return _provider_instance


def reset_provider():
    """Reset the provider singleton (for testing)."""
    global _provider_instance
    _provider_instance = None
