"""
Tests for personalization features.
"""

import pytest
from personalization.personality import PersonalityEngine
from personalization.preferences import PreferenceLearner


class TestPersonalityEngine:
    """Test personality analysis."""
    
    def test_analyze_formal_style(self):
        """Test detection of formal communication style."""
        engine = PersonalityEngine()
        
        formal_msg = "Could you please help me with this task? I would appreciate it."
        style = engine.analyze_communication_style(formal_msg)
        assert style == "formal"
    
    def test_analyze_casual_style(self):
        """Test detection of casual communication style."""
        engine = PersonalityEngine()
        
        casual_msg = "hey can u help me real quick? yeah that'd be cool"
        style = engine.analyze_communication_style(casual_msg)
        assert style == "casual"
    
    def test_analyze_neutral_style(self):
        """Test detection of neutral communication style."""
        engine = PersonalityEngine()
        
        neutral_msg = "I need help with a task."
        style = engine.analyze_communication_style(neutral_msg)
        assert style == "neutral"
    
    def test_analyze_brief_verbosity(self):
        """Test detection of brief messages."""
        engine = PersonalityEngine()
        
        brief_msg = "Yes"
        verbosity = engine.analyze_verbosity(brief_msg)
        assert verbosity == "brief"
    
    def test_analyze_detailed_verbosity(self):
        """Test detection of detailed messages."""
        engine = PersonalityEngine()
        
        # Need 30+ words for 'detailed' classification
        detailed_msg = "I would like you to help me understand this complex topic in great detail. " \
                      "There are many aspects to consider and I want to make sure that " \
                      "I understand everything thoroughly and completely before proceeding with the implementation."
        verbosity = engine.analyze_verbosity(detailed_msg)
        assert verbosity == "detailed"
    
    def test_extract_topics(self):
        """Test topic extraction from messages."""
        engine = PersonalityEngine()
        
        msg = "I need to go to the gym and then work on my project"
        topics = engine.extract_topics(msg)
        assert "health" in topics
        assert "work" in topics
    
    def test_extract_no_topics(self):
        """Test handling when no topics are detected."""
        engine = PersonalityEngine()
        
        msg = "Hello there"
        topics = engine.extract_topics(msg)
        assert isinstance(topics, list)


class TestPreferenceLearner:
    """Test preference learning."""
    
    def test_learner_singleton(self):
        """Test that PreferenceLearner tables are created."""
        learner = PreferenceLearner()
        # Should not raise error - tables should be created
        assert learner is not None
    
    def test_learn_preference(self):
        """Test learning a preference."""
        learner = PreferenceLearner()
        
        learner.learn_preference("test_pref", "test_value", confidence=0.8)
        result = learner.get_preference("test_pref")
        
        assert result is not None
        assert result["value"] == "test_value"
        assert result["confidence"] == 0.8
    
    def test_update_preference_confidence(self):
        """Test that confidence increases with evidence."""
        learner = PreferenceLearner()
        
        learner.learn_preference("greeting", "casual", confidence=0.6)
        learner.learn_preference("greeting", "casual", confidence=0.7)
        
        result = learner.get_preference("greeting")
        assert result["evidence_count"] >= 2
        assert result["confidence"] >= 0.6
    
    def test_get_nonexistent_preference(self):
        """Test getting a preference that doesn't exist."""
        learner = PreferenceLearner()
        result = learner.get_preference("nonexistent_pref_12345")
        assert result is None
    
    def test_log_interaction(self):
        """Test logging an interaction."""
        learner = PreferenceLearner()
        
        # Should not raise error
        learner.log_interaction(
            session_id="test_session",
            intent="TEST_INTENT",
            tool_used="test_tool",
            response_length=100
        )
