"""
Personality Engine for User Modeling
Builds and maintains a model of the user's personality, communication style, and preferences.
"""

import sqlite3
from typing import Dict, List, Optional
from datetime import datetime

from database.connection import get_db_connection
from config import DB_FILE
from utils.performance import cache


class PersonalityEngine:
    """
    Analyzes user interactions to build a personality profile.
    Tracks:
    - Communication style (formal/casual)
    - Verbosity preference (brief/detailed)
    - Emotional tone
    - Topics of interest
    - Correction patterns (what the user corrects frequently)
    """
    
    # Communication style indicators
    FORMAL_INDICATORS = ['please', 'thank you', 'could you', 'would you', 'appreciate']
    CASUAL_INDICATORS = ['hey', 'cool', 'yeah', 'nah', 'gonna', 'wanna']
    
    def __init__(self):
        self._cache = {}
    
    def analyze_communication_style(self, message: str) -> str:
        """
        Analyze a message to determine communication style.
        Returns: 'formal', 'casual', or 'neutral'
        """
        message_lower = message.lower()
        
        formal_count = sum(1 for indicator in self.FORMAL_INDICATORS if indicator in message_lower)
        casual_count = sum(1 for indicator in self.CASUAL_INDICATORS if indicator in message_lower)
        
        if formal_count > casual_count:
            return 'formal'
        elif casual_count > formal_count:
            return 'casual'
        else:
            return 'neutral'
    
    def analyze_verbosity(self, message: str) -> str:
        """
        Analyze user's message length preference.
        Returns: 'brief', 'moderate', or 'detailed'
        """
        word_count = len(message.split())
        
        if word_count < 10:
            return 'brief'
        elif word_count < 30:
            return 'moderate'
        else:
            return 'detailed'
    
    def extract_topics(self, message: str) -> List[str]:
        """
        Extract main topics from user message.
        Simple keyword extraction (can be enhanced with NLP).
        """
        # Common topics to track
        topic_keywords = {
            'work': ['work', 'job', 'meeting', 'deadline', 'project', 'boss', 'colleague'],
            'health': ['exercise', 'workout', 'gym', 'run', 'health', 'doctor', 'medicine'],
            'personal': ['family', 'friend', 'relationship', 'birthday', 'anniversary'],
            'finance': ['money', 'budget', 'expense', 'bill', 'payment', 'salary'],
            'learning': ['learn', 'study', 'course', 'book', 'education', 'skill'],
            'entertainment': ['movie', 'show', 'game', 'music', 'watch', 'listen']
        }
        
        message_lower = message.lower()
        detected_topics = []
        
        for topic, keywords in topic_keywords.items():
            if any(keyword in message_lower for keyword in keywords):
                detected_topics.append(topic)
        
        return detected_topics
    
    @cache(ttl_seconds=300)  # Cache personality profile for 5 minutes
    def get_personality_profile(self) -> Dict:
        """
        Build a comprehensive personality profile from historical data.
        """
        profile = {
            'communication_style': self._get_dominant_style(),
            'verbosity_preference': self._get_verbosity_preference(),
            'top_topics': self._get_top_topics(limit=5),
            'interaction_frequency': self._get_interaction_frequency(),
            'correction_patterns': self._get_correction_patterns()
        }
        
        return profile
    
    def _get_dominant_style(self) -> str:
        """Determine the user's dominant communication style from conversation history."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            # Get recent user messages
            cursor.execute('''
                SELECT user_message FROM conversations
                WHERE timestamp > datetime('now', '-30 days')
                ORDER BY timestamp DESC
                LIMIT 50
            ''')
            
            messages = [row[0] for row in cursor.fetchall()]
        
        if not messages:
            return 'neutral'
        
        # Analyze all messages
        styles = [self.analyze_communication_style(msg) for msg in messages]
        
        # Count occurrences
        style_counts = {'formal': 0, 'casual': 0, 'neutral': 0}
        for style in styles:
            style_counts[style] += 1
        
        # Return dominant style
        return max(style_counts, key=style_counts.get)
    
    def _get_verbosity_preference(self) -> str:
        """Determine if user prefers brief or detailed interactions."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT AVG(LENGTH(user_message)) as avg_length
                FROM conversations
                WHERE timestamp > datetime('now', '-30 days')
            ''')
            
            result = cursor.fetchone()
            
            if not result or not result[0]:
                return 'moderate'
            
            avg_length = result[0]
            
            if avg_length < 50:
                return 'brief'
            elif avg_length < 150:
                return 'moderate'
            else:
                return 'detailed'
    
    def _get_top_topics(self, limit: int = 5) -> List[tuple]:
        """Get user's most discussed topics."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT user_message FROM conversations
                WHERE timestamp > datetime('now', '-60 days')
            ''')
            
            messages = [row[0] for row in cursor.fetchall()]
        
        # Extract all topics
        all_topics = []
        for message in messages:
            all_topics.extend(self.extract_topics(message))
        
        # Count topic occurrences
        from collections import Counter
        topic_counts = Counter(all_topics)
        
        return topic_counts.most_common(limit)
    
    def _get_interaction_frequency(self) -> Dict:
        """Analyze how frequently user interacts."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT 
                    COUNT(*) as total_interactions,
                    COUNT(DISTINCT DATE(timestamp)) as active_days,
                    MIN(timestamp) as first_interaction
                FROM conversations
            ''')
            
            row = cursor.fetchone()
            
            if not row or row[0] == 0:
                return {'status': 'new_user', 'interactions_per_day': 0}
            
            total = row[0]
            active_days = row[1] or 1
            
            return {
                'total_interactions': total,
                'active_days': active_days,
                'interactions_per_day': round(total / active_days, 2),
                'first_interaction': row[2]
            }
    
    def _get_correction_patterns(self) -> List[str]:
        """
        Identify what the user frequently corrects.
        Helps understand user's priorities and expectations.
        """
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT user_correction, COUNT(*) as count
                FROM corrections
                GROUP BY user_correction
                ORDER BY count DESC
                LIMIT 5
            ''')
            
            return [row[0] for row in cursor.fetchall()]
    
    def get_adaptive_prompt_style(self) -> str:
        """
        Generate adaptive instructions for the AI based on user personality.
        Returns a string to inject into system prompts.
        """
        profile = self.get_personality_profile()
        
        style = profile['communication_style']
        verbosity = profile['verbosity_preference']
        
        instructions = []
        
        # Communication style adaptation
        if style == 'formal':
            instructions.append("Use professional, respectful language with proper grammar.")
        elif style == 'casual':
            instructions.append("Use friendly, conversational tone. Be more relaxed.")
        else:
            instructions.append("Use balanced, clear communication.")
        
        # Verbosity adaptation
        if verbosity == 'brief':
            instructions.append("Keep responses concise and to the point.")
        elif verbosity == 'detailed':
            instructions.append("Provide thorough explanations with examples.")
        else:
            instructions.append("Provide moderate detail in responses.")
        
        # Topic awareness
        if profile['top_topics']:
            topics = ', '.join([t[0] for t in profile['top_topics'][:3]])
            instructions.append(f"User frequently discusses: {topics}")
        
        return " ".join(instructions)
    
    def should_be_proactive(self) -> bool:
        """
        Determine if the assistant should proactively suggest things.
        Based on user's interaction patterns and preferences.
        """
        freq = self._get_interaction_frequency()
        
        # New users - don't be too proactive yet
        if freq.get('status') == 'new_user':
            return False
        
        # Active users who interact frequently - be more proactive
        if freq.get('interactions_per_day', 0) > 3:
            return True
        
        return False


# Singleton instance
_personality_engine = PersonalityEngine()

def get_personality_engine() -> PersonalityEngine:
    """Get the global personality engine instance."""
    return _personality_engine
