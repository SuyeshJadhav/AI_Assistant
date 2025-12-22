"""
LLM Service - Unified interface for all LLM providers.
Provider is selected based on LLM_PROVIDER environment variable.
"""
from services.llm_providers import get_llm_provider
from utils.logger import server_logger as logger


def ask_llm(prompt_messages, model=None):
    """
    Send messages to LLM and get a response.
    Uses the configured provider (ollama, groq, openai, or mock).
    
    Args:
        prompt_messages: List of message dicts with 'role' and 'content'
        model: Optional model name (provider will map to appropriate model)
    
    Returns:
        str: The LLM response text
    """
    try:
        provider = get_llm_provider()
        return provider.chat(prompt_messages, model)
    except Exception as e:
        logger.error(f"[LLM Error] {e}")
        return "I encountered an error generating a response."