"""
Intent classification layer for the agent.
Quickly identifies user intent before full agent reasoning.
"""

from typing import Optional
from services.llm import ask_llm
from config import SMALL_LLM_MODEL


class IntentClassifier:
    """Fast intent classification to route requests efficiently."""
    
    _instance = None  # Singleton instance
    
    INTENTS = {
        "PROFILE_QUERY": ["what do you know", "tell me about me", "my information", "what information"],
        "PROFILE_UPDATE": ["my favorite", "i like", "i prefer", "remember that i", "my name is"],
        "TODO_ADD": ["remind me", "add task", "add todo", "need to", "don't forget"],
        "TODO_GET": ["what tasks", "show todos", "my tasks", "what do i need"],
        "TODO_COMPLETE": ["finished", "completed", "done with", "marked as done"],
        "LOCATION_REMINDER": ["when i'm at", "when i get to", "remind me at", "near the"],
        "MEMORY_RECALL": ["what did we", "do you remember when", "last time we talked"],
        "FACT_QUERY": ["what is", "tell me about", "information about"],
        "GENERAL_CHAT": ["hello", "hi", "hey", "how are you", "thank you", "thanks"]
    }
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        self._cache = {}
        self._initialized = True
    
    def classify(self, user_input: str) -> Optional[str]:
        """
        Quickly classify user intent using keyword matching + LLM fallback.
        Returns intent string or None if uncertain.
        """
        user_lower = user_input.lower()
        
        # Fast keyword matching
        for intent, keywords in self.INTENTS.items():
            if any(keyword in user_lower for keyword in keywords):
                return intent
        
        # LLM fallback for ambiguous cases
        return self._llm_classify(user_input)
    
    def _llm_classify(self, user_input: str) -> Optional[str]:
        """Use small LLM for quick classification."""
        if user_input in self._cache:
            return self._cache[user_input]
        
        prompt = f"""Classify this user request into ONE category:
- PROFILE_QUERY: Asking what you know about them
- PROFILE_UPDATE: Telling you something about themselves
- TODO_ADD: Adding a task/reminder
- TODO_GET: Viewing their tasks
- TODO_COMPLETE: Marking task as done
- LOCATION_REMINDER: Location-based reminder
- MEMORY_RECALL: Asking about past conversations
- FACT_QUERY: Asking for general information
- GENERAL_CHAT: Casual conversation

User: "{user_input}"

Respond with ONLY the category name."""
        
        messages = [{'role': 'user', 'content': prompt}]
        result = ask_llm(messages, model=SMALL_LLM_MODEL).strip()
        
        # Cache result
        self._cache[user_input] = result
        return result if result in self.INTENTS else None
    
    def get_suggested_tool(self, intent: str) -> Optional[str]:
        """Map intent to suggested tool."""
        intent_to_tool = {
            "PROFILE_QUERY": "retrieve_all_profile_facts",
            "PROFILE_UPDATE": "update_user_profile",
            "TODO_ADD": "add_todo",
            "TODO_GET": "get_todos",
            "TODO_COMPLETE": "complete_todo",
            "LOCATION_REMINDER": "lookup_coordinates",
            "MEMORY_RECALL": "recall_memory",
            "GENERAL_CHAT": "CHAT"
        }
        return intent_to_tool.get(intent)


# Singleton instance
_intent_classifier = IntentClassifier()

def classify_intent(user_input: str) -> Optional[str]:
    """Classify user intent (singleton access)."""
    return _intent_classifier.classify(user_input)

def get_suggested_tool(intent: str) -> Optional[str]:
    """Get suggested tool for intent."""
    return _intent_classifier.get_suggested_tool(intent)
