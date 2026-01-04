"""
Profile tools - User profile management and fact verification.
"""

import datetime
import sqlite3
from typing import Optional

from database.connection import get_db_connection
from utils.logger import tools_logger as logger
from services.memory import memory_manager
from core.decorators import tool


@tool(name="update_user_profile")
def update_user_profile(key: str, value: str) -> str:
    """
    Updates the user profile in BOTH structured SQL and Semantic Vector memory.
    """
    try: 
        with get_db_connection() as conn:
            cursor = conn.cursor()
            now = datetime.datetime.now()
            
            sql = """
            INSERT OR REPLACE INTO user_profile 
                (key, value, source, confidence, last_verified_at, created_at, last_updated)
            VALUES 
                (?, ?, ?, ?, ?, 
                COALESCE((SELECT created_at FROM user_profile WHERE key = ?), ?), 
                ?)
            """
            cursor.execute(sql, (key.strip(), value.strip(), 'user_direct', 1.0, now, key.strip(), now, now))
            conn.commit()

        # Write to ChromaDB (Semantic)
        memory_text = f"User's {key} is {value}."
        memory_manager.add_semantic_memory(
            text=memory_text,
            metadata={
                "type": "user_profile",
                "key": key,
                "source": "user_update"
            }
        )

        return f"Profile updated: '{key}' is now '{value}'."
    
    except Exception as e:
        return f"Error updating user profile: {e}"


@tool(name="retrieve_all_profile_facts")
def retrieve_all_profile_facts() -> dict:
    """
    Fetch all key-value pairs from the user_profile table.
    Returns a dictionary of facts.
    """
    facts = {}
    sql = "SELECT key, value, source, confidence, last_verified_at FROM user_profile"

    try:
        with get_db_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute(sql)
            rows = cursor.fetchall()
            for row in rows:
                facts[row['key']] = {
                    'value': row['value'],
                    'source': row['source'],
                    'confidence': row['confidence'],
                    'last_verified_at': row['last_verified_at']
                }
        return facts
    except Exception as e:
        logger.error(f"Error retrieving user profile: {e}")
        return facts


@tool(name="verify_fact")
def verify_fact(key: str, is_correct: bool, new_value: Optional[str] = None) -> str:
    """
    Use this tool when the user answers a verification question.
    - key: The fact key (e.g. 'son_name')
    - is_correct: True if the user confirmed the existing value.
    - new_value: If is_correct is False, this is the corrected value.
    """
    now = datetime.datetime.now()

    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            if is_correct:
                cursor.execute("""
                    UPDATE user_profile 
                    SET confidence = 1.0, last_verified_at = ? 
                    WHERE key = ?
                """, (now, key))
                conn.commit()
                return f"Great! I've verified that '{key}' is correct."
            else:
                if not new_value:
                    return "I need the new value to correct this fact."
                cursor.execute("""
                    UPDATE user_profile 
                    SET value = ?, confidence = 1.0, last_verified_at = ?, source = 'user_correction'
                    WHERE key = ?
                """, (new_value, now, key))
                conn.commit()
                return f"Understood. I've updated '{key}' to '{new_value}'."
    except Exception as e:
        logger.error(f"Database error verifying fact: {e}")
        return f"Database error verifying fact: {e}"
