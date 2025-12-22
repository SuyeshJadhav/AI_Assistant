"""
Tool implementations for the Personal AI Assistant.
All tools are automatically registered using the @tool decorator.
"""

import datetime
import json
import sqlite3
import requests
from typing import Optional
from dateutil import parser as date_parser

from config import NOMINATIM_USER_AGENT
from database.connection import get_db_connection
from utils.text import normalize_entity
from utils.logger import tools_logger as logger
from services.memory import memory_manager
from core.decorators import tool


@tool(name="remember_fact")
def remember_fact(entity: str, attribute: str, value: str) -> str:
    """
    Stores a specific fact in BOTH structured SQL and Semantic Vector memory.
    """    
    normalized_entity = normalize_entity(entity)
    timestamp = datetime.datetime.now()
    
    # 1. Write to SQLite (Structured)
    sql = "INSERT OR REPLACE INTO memory (entity, attribute, value, created_at) VALUES (?, ?, ?, ?)"
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, (normalized_entity, attribute.lower(), value, timestamp))
            
        # 2. Write to ChromaDB (Semantic) <--- NEW ADDITION
        # We format it as a natural sentence so the AI can find it later via fuzzy search
        memory_text = f"I remember that the {attribute} of {normalized_entity} is {value}."
        memory_manager.add_semantic_memory(
            text=memory_text,
            metadata={
                "type": "fact",
                "entity": normalized_entity,
                "attribute": attribute
            }
        )
        
        return f"Okay, I've remembered that '{attribute}' of '{entity}' is '{value}'."
    except Exception as e:
        return f"Sorry, error remembering that: {e}"

@tool(name="recall_fact")
def recall_fact(entity: str, attribute: str) -> Optional[str]:
    """
    Use this tool to retrieve a specific fact about an entity that was previously stored.
    - entity: The main subject you are asking about.
    - attribute: The specific property you want to know.
    Returns the stored fact or None if not found.
    """
    normalized_entity = normalize_entity(entity)
    sql = "SELECT value FROM memory WHERE entity = ? AND attribute = ? LIMIT 1"

    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, (normalized_entity, attribute.lower()))
            result = cursor.fetchone()
            return result[0] if result else None
    except Exception as e:
        logger.error(f"Error recalling fact: {e}")
        return None

@tool(name="add_todo")
def add_todo(task: str) -> str:
    """
    Add a new task to the user's ongoing to-do list.
    - task: The full description of the task (e.g. 'Buy groceries', 'Call mom')
    Returns a confirmation message.
    """
    sql = "INSERT INTO todos (task, created_at) VALUES (?, ?)"
    timestamp = datetime.datetime.now()

    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, (task, timestamp))
            conn.commit()
        return f"Okay, I've added '{task}' to your to-do list."
    except Exception as e:
        logger.error(f"Database error adding todo: {e}")
        return f"Sorry, I had an error adding the task: {e}"

@tool(name="get_todos")
def get_todos() -> list[str]:
    """
    Retrieve all 'pending' tasks from the user's to-do list.
    Returns a list of task strings.
    """
    sql = "SELECT task FROM todos WHERE status = 'pending' ORDER BY created_at ASC"

    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql)
            tasks = [row[0] for row in cursor.fetchall()]
            return tasks
    except Exception as e:
        logger.error(f"Database error retrieving todos: {e}")
        return []@tool(name="complete_todo")
def complete_todo(task: str) -> str:
    """
    Mark a task on the to-do list as 'complete'.
    - task: The exact (or very similar) text of the task to be marked as complete.
    Returns a confirmation message.
    """
    sql = "UPDATE todos SET status = 'complete', completed_at = ? WHERE LOWER(task) = ? AND status = 'pending'"
    timestamp = datetime.datetime.now()

    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, (timestamp, task.lower()))
            if cursor.rowcount > 0:
                conn.commit()
                return f"Great, I've marked '{task}' as complete."
            else:
                return f"I couldn't find a pending to-do that matches '{task}'."
    except Exception as e:
        logger.error(f"Database error completing todo: {e}")
        return f"Sorry, I couldn't update your to-do list right now: {e}"

@tool(name="add_time_reminder")
def add_time_reminder(task: str, datetime_str: str) -> str:
    """
    Create a time-based reminder that triggers at a specific date/time.
    - task: The full description of what to be reminded about (e.g., 'call mom', 'team meeting').
    - datetime_str: Natural language datetime (e.g., 'tomorrow at 3pm', '2024-12-25 10:00', 'next Monday 2pm').
    Returns a confirmation message with reminder ID.
    """
    try:
        # Parse flexible datetime string (fuzzy=True allows natural language)
        remind_at = date_parser.parse(datetime_str, fuzzy=True)
        
        # Validate reminder is not in the past
        now = datetime.datetime.now()
        if remind_at <= now:
            return f"Error: Cannot set reminder in the past. Parsed time: {remind_at.strftime('%Y-%m-%d %H:%M')}"
        
        # Insert into database
        sql = """
            INSERT INTO time_reminders (title, remind_at, created_at) 
            VALUES (?, ?, ?)
        """
        
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, (task, remind_at, now))
            reminder_id = cursor.lastrowid
            conn.commit()
        
        formatted_time = remind_at.strftime('%A, %B %d, %Y at %I:%M %p')
        return f"✓ Reminder set (ID: {reminder_id}): '{task}' on {formatted_time}"
        
    except ValueError as e:
        logger.error(f"Date parsing error: {e}")
        return f"Error: Could not understand the datetime '{datetime_str}'. Try formats like 'tomorrow at 3pm' or '2024-12-25 14:00'"
    except Exception as e:
        logger.error(f"Database error adding time reminder: {e}")
        return f"Error adding time reminder: {e}"


@tool(name="get_time_reminders")
def get_time_reminders() -> list[dict]:
    """
    Retrieve all pending time-based reminders.
    Returns a list of reminder dictionaries with id, title, description, remind_at (ISO), and formatted time.
    """
    sql = """
        SELECT id, title, description, remind_at 
        FROM time_reminders 
        WHERE status = 'pending' 
        ORDER BY remind_at ASC
    """
    
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql)
            rows = cursor.fetchall()
            
            reminders = []
            for row in rows:
                remind_at = datetime.datetime.fromisoformat(row[3]) if isinstance(row[3], str) else row[3]
                reminders.append({
                    'id': row[0],
                    'title': row[1],
                    'description': row[2] if row[2] else '',
                    'remind_at': remind_at.isoformat(),
                    'remind_at_formatted': remind_at.strftime('%A, %B %d, %Y at %I:%M %p')
                })
            
            return reminders
            
    except Exception as e:
        logger.error(f"Database error retrieving time reminders: {e}")
        return []


@tool(name="cancel_time_reminder")
def cancel_time_reminder(reminder_id: int) -> str:
    """
    Cancel a time-based reminder by marking it as cancelled.
    - reminder_id: The ID of the reminder to cancel.
    Returns a confirmation message.
    """
    sql = "UPDATE time_reminders SET status = 'cancelled' WHERE id = ? AND status = 'pending'"
    
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, (reminder_id,))
            
            if cursor.rowcount > 0:
                conn.commit()
                return f"✓ Reminder #{reminder_id} has been cancelled."
            else:
                return f"Could not find a pending reminder with ID {reminder_id}."
                
    except Exception as e:
        logger.error(f"Database error cancelling time reminder: {e}")
        return f"Error cancelling reminder: {e}"


@tool(name="add_location_reminder")
def add_location_reminder(task: str, latitude: float, longitude: float) -> str:
    """
    Store a reminder that triggers at a specific location.
    - task: The full description of the task (e.g. 'get milk').
    - latitude: The latitude of the location.
    - longitude: The longitude of the location.
    Returns a confirmation message.
    """
    sql = "INSERT INTO location_reminders (task, latitude, longitude, created_at) VALUES (?, ?, ?, ?)"
    timestamp = datetime.datetime.now()

    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, (task, latitude, longitude, timestamp))
            conn.commit()
        return f"Reminder saved: '{task}' at location ({latitude}, {longitude})."
    except Exception as e:
        logger.error(f"Database error adding location reminder: {e}")
        return f"Error adding location reminder: {e}"

@tool(name="lookup_coordinates")
def lookup_coordinates(location_query: str) -> str:
    """
    Find the GPS latitude and longitude for a search query.
    - location_query: The full search string (e.g., "Food Lion near Crab Orchard, Raleigh, NC").
    Returns a JSON string of the coordinates or an error message.
    """
    if not location_query or not location_query.strip():
        return "Error: Empty location query."

    logger.info(f"Looking up coordinates for: {location_query}")
    url = "https://nominatim.openstreetmap.org/search"
    params = {'q': location_query, 'format': 'json', 'limit': 1}
    headers = {'User-Agent': NOMINATIM_USER_AGENT}

    try:
        response = requests.get(url, params=params, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()

        if data:
            lat = float(data[0]['lat'])
            lon = float(data[0]['lon'])
            return json.dumps({"latitude": lat, "longitude": lon})
        else:
            return "Error: Location not found."
    except requests.exceptions.RequestException as e:
        return f"Error: Could not connect to location service: {e}"
    except (KeyError, ValueError) as e:
        return f"Error: Unexpected response from location service: {e}"

@tool(name="update_user_profile")
def update_user_profile(key: str, value: str) -> str:
    """
    Updates the user profile in BOTH structured SQL and Semantic Vector memory.
    """
    try: 
        # 1. Write to SQLite (Structured)
        with get_db_connection() as conn:
            cursor = conn.cursor()
            now = datetime.datetime.now()
            
            # (Using the 8-parameter query we fixed earlier)
            sql = """
            INSERT OR REPLACE INTO user_profile 
                (key, value, source, confidence, last_verified_at, created_at, last_updated)
            VALUES 
                (?, ?, ?, ?, ?, 
                COALESCE((SELECT created_at FROM user_profile WHERE key = ?), ?), 
                ?)
            """
            # defaulting source='user_direct', confidence=1.0
            cursor.execute(sql, (key.strip(), value.strip(), 'user_direct', 1.0, now, key.strip(), now, now))
            conn.commit()

        # 2. Write to ChromaDB (Semantic) <--- NEW ADDITION
        # This ensures that if you ask "What food do I like?", semantic search finds this update.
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

@tool(name="recall_memory")
def recall_memory(query: str) -> str:
    """
    Searches long-term memory using ChromaDB.
    """
    try:
        logger.info(f"Searching semantic memory for: '{query}'")
        results = memory_manager.search_memories(query, n_results=5)
        
        if not results:
            return "No relevant past memories found."
        
        formatted_memories = "Found relevant memories:\n"
        for i, mem in enumerate(results):
            # Simple formatting
            formatted_memories += f"{i+1}. {mem['content']}\n"
            
        return formatted_memories

    except Exception as e:
        return f"Error searching memory: {e}"
