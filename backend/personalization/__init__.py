"""
Personalization modules for the Personal AI Assistant.
Makes the assistant adapt to user preferences and patterns.
"""

from personalization.personality import get_personality_engine, PersonalityEngine
from personalization.preferences import get_preference_learner, PreferenceLearner
from personalization.suggestions import get_suggestion_engine, SuggestionEngine

__all__ = [
    'get_personality_engine',
    'PersonalityEngine',
    'get_preference_learner',
    'PreferenceLearner',
    'get_suggestion_engine',
    'SuggestionEngine'
]
