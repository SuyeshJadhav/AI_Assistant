"""
LLM Provider - Groq Cloud Provider.
Uses Groq for fast, free-tier LLM inference.
"""
from typing import List, Dict, Optional
import config
from utils.logger import server_logger as logger


class GroqProvider:
    """Groq cloud provider - fast inference, free tier available."""
    
    def __init__(self):
        if not config.GROQ_API_KEY:
            raise ValueError("GROQ_API_KEY environment variable is required")
        from groq import Groq
        self.client = Groq(api_key=config.GROQ_API_KEY)
        logger.info("[Groq] Provider initialized")
    
    def chat(self, messages: List[Dict], model: Optional[str] = None) -> str:
        # Map local model names to Groq equivalents
        model_mapping = {
            "llama3.2": "llama-3.3-70b-versatile",
            "phi3:mini": "llama-3.1-8b-instant",
        }
        model = model_mapping.get(model, model) or "llama-3.3-70b-versatile"
        
        logger.debug(f"[Groq] Calling model: {model}")
        response = self.client.chat.completions.create(
            model=model,
            messages=messages
        )
        return response.choices[0].message.content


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
        logger.info("[LLM] Using Groq provider")
        _provider_instance = GroqProvider()
    
    return _provider_instance


def reset_provider():
    """Reset the provider singleton (for testing)."""
    global _provider_instance
    _provider_instance = None
