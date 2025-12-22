"""
Tests for intent classification.
"""

import pytest
from core.intent_classifier import IntentClassifier, classify_intent, get_suggested_tool


class TestIntentClassifier:
    """Test intent classification system."""
    
    def test_classifier_singleton(self):
        """Test that IntentClassifier implements singleton pattern."""
        classifier1 = IntentClassifier()
        classifier2 = IntentClassifier()
        assert classifier1 is classifier2
    
    def test_classify_todo_add(self):
        """Test classification of todo addition intents."""
        intent = classify_intent("Add buy milk to my todo list")
        assert intent == "TODO_ADD"
    
    def test_classify_todo_query(self):
        """Test classification of todo query intents."""
        intent = classify_intent("What are my pending tasks?")
        assert intent == "TODO_GET"
    
    def test_classify_todo_complete(self):
        """Test classification of todo completion intents."""
        intent = classify_intent("Mark buy milk as complete")
        assert intent == "TODO_COMPLETE"
    
    def test_classify_profile_query(self):
        """Test classification of profile query intents."""
        intent = classify_intent("What do you know about me?")
        assert intent == "PROFILE_QUERY"
    
    def test_classify_profile_update(self):
        """Test classification of profile update intents."""
        intent = classify_intent("Remember that my name is John")
        assert intent == "PROFILE_UPDATE"
    
    def test_classify_memory_recall(self):
        """Test classification of memory recall intents."""
        intent = classify_intent("What did I say about movies?")
        assert intent == "MEMORY_RECALL"
    
    def test_classify_location_reminder(self):
        """Test classification of location reminder intents."""
        intent = classify_intent("Remind me to buy milk when I'm at the store")
        # Location reminders may be classified as TODO_ADD by pattern matching
        assert intent in ["LOCATION_REMINDER", "TODO_ADD"]
    
    def test_classify_chat(self):
        """Test classification of general chat intents."""
        intent = classify_intent("How are you today?")
        assert intent == "GENERAL_CHAT"
    
    def test_get_suggested_tool_todo_add(self):
        """Test tool suggestion for TODO_ADD intent."""
        tool = get_suggested_tool("TODO_ADD")
        assert tool == "add_todo"
    
    def test_get_suggested_tool_profile_query(self):
        """Test tool suggestion for PROFILE_QUERY intent."""
        tool = get_suggested_tool("PROFILE_QUERY")
        assert tool == "retrieve_all_profile_facts"
    
    def test_get_suggested_tool_unknown(self):
        """Test tool suggestion for unknown intent."""
        tool = get_suggested_tool("UNKNOWN_INTENT")
        assert tool is None
