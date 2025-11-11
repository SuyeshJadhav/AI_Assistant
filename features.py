import sqlite3
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from haversine import haversine, Unit # Import haversine
from archive.helper import ask_llm # Import our existing ask_llm

DB_FILE = 'assistant_memory.db'

# --- FEATURE 1: Proactive Reminders ---
class ProactiveAssistant:
    """
    Analyzes user patterns and proactively suggests actions.
    """
    
    def __init__(self, db_file: str = DB_FILE):
        self.db_file = db_file
    
    def check_overdue_todos(self) -> List[str]:
        """
        Check for todos that have been pending for too long.
        """
        with sqlite3.connect(self.db_file) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Tasks pending for more than 7 days
            threshold = datetime.now() - timedelta(days=7)
            
            cursor.execute("""
                SELECT task, created_at 
                FROM todos 
                WHERE status = 'pending' 
                AND created_at < ?
                ORDER BY created_at ASC
            """, (threshold,))
            
            overdue = []
            for row in cursor.fetchall():
                task = row['task']
                created_at = datetime.fromisoformat(row['created_at'])
                days_old = (datetime.now() - created_at).days
                overdue.append(f"{task} (pending for {days_old} days)")
            
            return overdue
    
    def suggest_based_on_time(self) -> Optional[str]:
        """
        Make contextual suggestions based on time of day.
        """
        hour = datetime.now().hour
        
        if 6 <= hour < 9:
            return "Good morning! Would you like me to review your schedule for today?"
        elif 18 <= hour < 20:
            return "Good evening! Would you like to wind down and plan for tomorrow?"
        
        return None
    
    # We will add analyze_completion_patterns after we update the DB
    
# --- FEATURE 2: Context-Aware Suggestions ---
class ContextEngine:
    """
    Provides intelligent suggestions based on current context.
    """
    
    def __init__(self, db_file: str = DB_FILE):
        self.db_file = db_file
    
    def get_nearby_reminders(self, location: Dict, radius_meters: int = 1000) -> List[str]:
        """
        Check for location-based reminders nearby.
        """
        with sqlite3.connect(self.db_file) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT task, latitude, longitude 
                FROM location_reminders 
                WHERE status = 'pending'
            """)
            
            nearby = []
            user_loc = (location.get('latitude'), location.get('longitude'))
            
            if not user_loc[0] or not user_loc[1]:
                return []
                
            for row in cursor.fetchall():
                task = row['task']
                task_loc = (row['latitude'], row['longitude'])
                
                # Use haversine for accurate distance
                distance = haversine(user_loc, task_loc, unit=Unit.METERS)
                
                if distance <= radius_meters:
                    nearby.append(task)
            
            return nearby

# --- FEATURE 3: Learning from Corrections ---
class CorrectionLearner:
    """
    Learns from user corrections to improve over time.
    """
    
    def __init__(self, db_file: str = DB_FILE):
        self.db_file = db_file
        # Note: _initialize_corrections_table is called from memory.py
    
    def record_correction(self, original: str, correction: str, context: str = "") -> str:
        """
        Store a correction when user corrects the assistant.
        """
        with sqlite3.connect(self.db_file) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO corrections (original_response, user_correction, context)
                VALUES (?, ?, ?)
            """, (original, correction, context))
            conn.commit()
        return "Thanks, I'll remember that correction."

    def get_recent_corrections(self, limit: int = 5) -> List[Dict]:
        """
        Analyze common correction patterns.
        """
        with sqlite3.connect(self.db_file) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT original_response, user_correction FROM corrections ORDER BY timestamp DESC LIMIT ?", (limit,))
            
            corrections = []
            for row in cursor.fetchall():
                corrections.append({
                    "original": row["original_response"],
                    "correction": row["user_correction"]
                })
            return corrections
            
    def apply_learnings_to_prompt(self) -> str:
        """
        Generate prompt additions based on learned corrections.
        """
        corrections = self.get_recent_corrections()
        
        if not corrections:
            return ""
        
        correction_list = "\n".join([
            f"- When I said '{c['original']}', you corrected me to '{c['correction']}'"
            for c in corrections
        ])
        
        correction_guidance = f"""
        **LEARNED CORRECTIONS (Priority):**
        You MUST pay attention to these past corrections to avoid repeating mistakes:
        {correction_list}
        """
        
        return correction_guidance

# --- FEATURE 4: Curiosity-Driven Questions ---
class CuriosityEngine:
    """
    Scans memory for low-confidence facts and generates verification questions.
    """
    def __init__(self, db_file: str = DB_FILE):
        self.db_file = db_file

    def get_proactive_question(self) -> Optional[str]:
        """
        Finds a low-confidence fact and asks the user to verify it.
        """
        import json
        from archive.helper import ask_llm
        
        with sqlite3.connect(self.db_file) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Find facts with low confidence
            cursor.execute("""
                SELECT key, value, confidence 
                FROM user_profile 
                WHERE confidence < 0.9 
                ORDER BY RANDOM() 
                LIMIT 1
            """)
            fact = cursor.fetchone()
            
            if not fact:
                return None

            key, value, confidence = fact['key'], fact['value'], fact['confidence']

            # UPDATED PROMPT: Strict constraints to prevent hallucinated conversation
            prompt = f"""
            Task: Generate a verification question for the user.
            
            Fact Context:
            - Key: {key}
            - Current Value: {value}
            - Confidence: {confidence}
            
            Instructions:
            1. Write a single, casual question to check if this fact is true.
            2. OUTPUT ONLY THE QUESTION. Do not write "User:", "Assistant:", or simulate a reply.
            3. Keep it under 20 words.
            """
            
            messages = [{'role': 'user', 'content': prompt}]
            question = ask_llm(messages, model='phi3:mini')
            
            # Extra safety: split by newlines and take the first line just in case
            return question.strip().split('\n')[0]
     
# --- FEATURE 5: Conversation Memory ---
class ConversationMemory:
    """
    Maintains rich conversation history with summaries.
    """
    
    def __init__(self, db_file: str = DB_FILE):
        self.db_file = db_file
        # Note: _initialize_conversation_table is called from memory.py

    def add_turn(self, session_id: str, user_msg: str, assistant_msg: str):
        """Store a conversation turn."""
        with sqlite3.connect(self.db_file) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO conversations (session_id, user_message, assistant_message)
                VALUES (?, ?, ?)
            """, (session_id, user_msg, assistant_msg))
            conn.commit()
    
    def get_recent_context(self, session_id: str, n_turns: int = 10) -> List[Dict]:
        """Get recent conversation for context."""
        with sqlite3.connect(self.db_file) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("""
                SELECT user_message, assistant_message
                FROM conversations
                WHERE session_id = ?
                ORDER BY timestamp DESC
                LIMIT ?
            """, (session_id, n_turns))
            
            turns = []
            for row in cursor.fetchall():
                # We build the history for the LLM
                turns.append({'role': 'assistant', 'content': row['assistant_message']})
                turns.append({'role': 'user', 'content': row['user_message']})
            
            return list(reversed(turns)) # Oldest first

    def summarize_conversation(self, session_id: str) -> str:
        """
        Use LLM to create a summary of the conversation.
        Call this periodically to compress old conversations.
        """
        turns = self.get_recent_context(session_id, n_turns=20)
        
        if not turns:
            return ""
        
        conversation_text = "\n".join([
            f"{t['role']}: {t['content']}"
            for t in turns
        ])
        
        prompt = f"""
        Summarize this conversation in 2-3 sentences, focusing on:
        - Key facts learned about the user
        - Important decisions or preferences mentioned
        - Any ongoing tasks or goals
        
        Conversation:
        {conversation_text}
        
        Summary:
        """
        
        # Use our existing helper
        messages = [{'role': 'user', 'content': prompt}]
        # Using a small, fast model for summarization
        summary = ask_llm(messages, model='phi3:mini') 
        
        # Store summary in database
        # (Implementation of storing/using summary is a future step)
        print(f"Session {session_id} summary: {summary}")
        return summary