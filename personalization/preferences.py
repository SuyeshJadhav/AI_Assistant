"""
User Preference Learning System
Learns from user interactions to personalize responses and suggestions.
"""

import sqlite3
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from collections import Counter

from config import DB_FILE
from database.connection import get_db_connection
from utils.performance import cache


class PreferenceLearner:
    """
    Learns and adapts to user preferences over time.
    Tracks patterns like:
    - Preferred communication style (formal/casual)
    - Common topics of interest
    - Frequently used features
    - Active hours
    - Response length preferences
    """
    
    def __init__(self):
        self._ensure_tables()
    
    def _ensure_tables(self):
        """Create preference tracking tables if they don't exist."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            # User interaction patterns
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS interaction_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT,
                    intent TEXT,
                    tool_used TEXT,
                    response_length INTEGER,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    hour_of_day INTEGER,
                    day_of_week INTEGER
                )
            ''')
            
            # Learned preferences
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS learned_preferences (
                    key TEXT PRIMARY KEY,
                    value TEXT,
                    confidence REAL DEFAULT 0.5,
                    evidence_count INTEGER DEFAULT 1,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            conn.commit()
    
    def log_interaction(self, session_id: str, intent: str, tool_used: str, response_length: int):
        """Log a user interaction for pattern learning."""
        now = datetime.now()
        
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO interaction_log 
                (session_id, intent, tool_used, response_length, hour_of_day, day_of_week)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (session_id, intent, tool_used, response_length, now.hour, now.weekday()))
            conn.commit()
    
    def get_preferred_response_length(self) -> str:
        """
        Analyze past interactions to determine if user prefers brief or detailed responses.
        Returns: 'brief', 'moderate', or 'detailed'
        """
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT AVG(response_length) as avg_length
                FROM interaction_log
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
    
    def get_active_hours(self) -> List[int]:
        """
        Identify user's most active hours.
        Returns list of hours (0-23) when user is most active.
        """
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT hour_of_day, COUNT(*) as count
                FROM interaction_log
                WHERE timestamp > datetime('now', '-30 days')
                GROUP BY hour_of_day
                ORDER BY count DESC
                LIMIT 5
            ''')
            
            return [row[0] for row in cursor.fetchall()]
    
    @cache(ttl_seconds=300)  # Cache common intents for 5 minutes
    def get_common_intents(self, limit: int = 5) -> List[tuple]:
        """
        Get most common user intents/activities.
        Returns list of (intent, count) tuples.
        """
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT intent, COUNT(*) as count
                FROM interaction_log
                WHERE timestamp > datetime('now', '-30 days')
                GROUP BY intent
                ORDER BY count DESC
                LIMIT ?
            ''', (limit,))
            
            return [(row[0], row[1]) for row in cursor.fetchall()]
    
    def learn_preference(self, key: str, value: str, confidence: float = 0.7):
        """
        Store a learned preference with confidence score.
        Higher confidence = more certain about the preference.
        """
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            # Check if preference exists
            cursor.execute('SELECT evidence_count, confidence FROM learned_preferences WHERE key = ?', (key,))
            existing = cursor.fetchone()
            
            if existing:
                # Update with increased confidence
                new_count = existing[0] + 1
                new_confidence = min(1.0, (existing[1] + confidence) / 2)  # Average confidences
                
                cursor.execute('''
                    UPDATE learned_preferences
                    SET value = ?, confidence = ?, evidence_count = ?, last_updated = ?
                    WHERE key = ?
                ''', (value, new_confidence, new_count, datetime.now(), key))
            else:
                # New preference
                cursor.execute('''
                    INSERT INTO learned_preferences (key, value, confidence, evidence_count)
                    VALUES (?, ?, ?, 1)
                ''', (key, value, confidence))
            
            conn.commit()
    
    def get_preference(self, key: str) -> Optional[Dict]:
        """Get a learned preference with its metadata."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT value, confidence, evidence_count, last_updated
                FROM learned_preferences
                WHERE key = ?
            ''', (key,))
            
            row = cursor.fetchone()
            if row:
                return {
                    'value': row[0],
                    'confidence': row[1],
                    'evidence_count': row[2],
                    'last_updated': row[3]
                }
            return None
    
    def get_all_preferences(self, min_confidence: float = 0.5) -> Dict:
        """Get all learned preferences above a confidence threshold."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT key, value, confidence, evidence_count
                FROM learned_preferences
                WHERE confidence >= ?
                ORDER BY confidence DESC
            ''', (min_confidence,))
            
            preferences = {}
            for row in cursor.fetchall():
                preferences[row[0]] = {
                    'value': row[1],
                    'confidence': row[2],
                    'evidence_count': row[3]
                }
            
            return preferences
    
    def suggest_optimal_interaction_time(self) -> str:
        """Suggest best time to proactively reach out to user."""
        active_hours = self.get_active_hours()
        
        if not active_hours:
            return "User interaction patterns not yet established"
        
        now = datetime.now()
        current_hour = now.hour
        
        # Check if current hour is in active hours
        if current_hour in active_hours:
            return "Now is a good time (user is typically active)"
        
        # Find next active hour
        future_hours = [h for h in active_hours if h > current_hour]
        if future_hours:
            next_hour = min(future_hours)
            return f"Best to wait until {next_hour}:00 (user's active hour)"
        else:
            next_hour = min(active_hours)
            return f"Best to wait until tomorrow at {next_hour}:00"


# Singleton instance
_preference_learner = PreferenceLearner()

def get_preference_learner() -> PreferenceLearner:
    """Get the global preference learner instance."""
    return _preference_learner
