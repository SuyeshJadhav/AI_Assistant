"""
Proactive Suggestion Engine
Generates helpful suggestions based on learned patterns and context.
"""

from typing import List, Dict, Optional
from datetime import datetime, timedelta

from database.connection import get_db_connection
from personalization.preferences import get_preference_learner
from personalization.personality import get_personality_engine


class SuggestionEngine:
    """
    Proactively suggests actions, reminders, and insights to the user.
    Based on:
    - Historical patterns
    - Time of day
    - Incomplete tasks
    - Recurring activities
    """
    
    def __init__(self):
        self.preference_learner = get_preference_learner()
        self.personality_engine = get_personality_engine()
    
    def generate_morning_suggestions(self) -> List[str]:
        """Generate helpful suggestions for morning time."""
        suggestions = []
        
        # Check for pending todos
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT task FROM todos
                WHERE completed = 0
                ORDER BY created_at ASC
                LIMIT 3
            ''')
            
            pending_tasks = [row[0] for row in cursor.fetchall()]
        
        if pending_tasks:
            suggestions.append(f"You have {len(pending_tasks)} pending tasks. Would you like to review them?")
        
        # Check for today's location reminders
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT COUNT(*) FROM location_reminders
                WHERE completed = 0
            ''')
            
            reminder_count = cursor.fetchone()[0]
        
        if reminder_count > 0:
            suggestions.append(f"You have {reminder_count} location-based reminders set.")
        
        return suggestions
    
    def generate_evening_suggestions(self) -> List[str]:
        """Generate helpful suggestions for evening time."""
        suggestions = []
        
        # Check for completed tasks today
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT COUNT(*) FROM todos
                WHERE completed = 1
                AND datetime(completed_at) >= datetime('now', 'start of day')
            ''')
            
            completed_today = cursor.fetchone()[0]
        
        if completed_today > 0:
            suggestions.append(f"Great job! You completed {completed_today} tasks today.")
        
        # Suggest planning for tomorrow
        suggestions.append("Would you like to add any tasks for tomorrow?")
        
        return suggestions
    
    def suggest_based_on_patterns(self) -> List[str]:
        """Generate suggestions based on learned interaction patterns."""
        suggestions = []
        
        # Get common intents
        common_intents = self.preference_learner.get_common_intents(limit=3)
        
        if common_intents:
            top_intent = common_intents[0][0]
            
            # Suggest related actions
            if 'todo' in top_intent.lower():
                suggestions.append("I notice you frequently manage tasks. Want to review your list?")
            elif 'profile' in top_intent.lower():
                suggestions.append("You often update your profile. Anything new to share?")
            elif 'location' in top_intent.lower():
                suggestions.append("Need to set any location-based reminders?")
        
        return suggestions
    
    def suggest_incomplete_items(self) -> List[str]:
        """Remind about incomplete todos and reminders."""
        suggestions = []
        
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            # Old pending todos (created > 7 days ago)
            cursor.execute('''
                SELECT task, created_at FROM todos
                WHERE completed = 0
                AND datetime(created_at) <= datetime('now', '-7 days')
                ORDER BY created_at ASC
                LIMIT 3
            ''')
            
            old_todos = cursor.fetchall()
        
        if old_todos:
            suggestions.append(f"You have {len(old_todos)} tasks pending for over a week. Want to review or delete them?")
        
        return suggestions
    
    def suggest_context_aware_actions(self, current_context: Dict) -> List[str]:
        """
        Generate suggestions based on current context.
        
        Args:
            current_context: Dictionary with keys like 'time_of_day', 'location', 'recent_activity'
        """
        suggestions = []
        
        time_of_day = current_context.get('time_of_day', 'unknown')
        
        if time_of_day == 'morning':
            suggestions.extend(self.generate_morning_suggestions())
        elif time_of_day == 'evening':
            suggestions.extend(self.generate_evening_suggestions())
        
        # Add pattern-based suggestions
        suggestions.extend(self.suggest_based_on_patterns())
        
        # Add incomplete item reminders (not too frequently)
        if datetime.now().hour in [9, 15, 20]:  # Suggest at specific hours
            suggestions.extend(self.suggest_incomplete_items())
        
        return suggestions[:3]  # Limit to top 3 suggestions
    
    def should_make_suggestion(self) -> bool:
        """
        Determine if now is a good time to make a proactive suggestion.
        Based on user's interaction patterns and preferences.
        """
        # Check if user prefers proactive suggestions
        if not self.personality_engine.should_be_proactive():
            return False
        
        # Check if we're in user's active hours
        active_hours = self.preference_learner.get_active_hours()
        current_hour = datetime.now().hour
        
        if current_hour not in active_hours:
            return False
        
        # Check last interaction time - don't suggest too frequently
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT timestamp FROM conversations
                ORDER BY timestamp DESC
                LIMIT 1
            ''')
            
            last_interaction = cursor.fetchone()
        
        if last_interaction:
            last_time = datetime.fromisoformat(last_interaction[0])
            time_since = datetime.now() - last_time
            
            # Only suggest if at least 2 hours passed since last interaction
            if time_since < timedelta(hours=2):
                return False
        
        return True
    
    def get_next_suggestion(self, context: Optional[Dict] = None) -> Optional[str]:
        """
        Get a single actionable suggestion.
        Returns None if no good suggestion or bad timing.
        """
        if not self.should_make_suggestion():
            return None
        
        if context is None:
            # Build default context
            hour = datetime.now().hour
            if 6 <= hour < 12:
                time_of_day = 'morning'
            elif 12 <= hour < 18:
                time_of_day = 'afternoon'
            else:
                time_of_day = 'evening'
            
            context = {'time_of_day': time_of_day}
        
        suggestions = self.suggest_context_aware_actions(context)
        
        return suggestions[0] if suggestions else None


# Singleton instance
_suggestion_engine = SuggestionEngine()

def get_suggestion_engine() -> SuggestionEngine:
    """Get the global suggestion engine instance."""
    return _suggestion_engine
