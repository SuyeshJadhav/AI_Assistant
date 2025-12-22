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


def _haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate the great-circle distance between two points on Earth using Haversine formula.
    Returns distance in kilometers.
    """
    import math
    R = 6371  # Earth's radius in kilometers
    
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)
    
    a = math.sin(delta_lat / 2) ** 2 + \
        math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    
    return R * c


def _get_saved_place(name: str) -> dict | None:
    """Check if we have a saved place with this name."""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT latitude, longitude, display_name FROM saved_places WHERE LOWER(name) = LOWER(?) ORDER BY usage_count DESC LIMIT 1",
                (name.strip(),)
            )
            row = cursor.fetchone()
            if row:
                return {"latitude": row[0], "longitude": row[1], "display_name": row[2]}
    except Exception as e:
        logger.error(f"Error checking saved places: {e}")
    return None


def _save_place(name: str, latitude: float, longitude: float, display_name: str = None):
    """Save or update a place in the cache."""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            now = datetime.datetime.now()
            
            # Check if exists
            cursor.execute("SELECT id, usage_count FROM saved_places WHERE LOWER(name) = LOWER(?)", (name.strip(),))
            existing = cursor.fetchone()
            
            if existing:
                # Update usage count
                cursor.execute(
                    "UPDATE saved_places SET usage_count = ?, last_used_at = ? WHERE id = ?",
                    (existing[1] + 1, now, existing[0])
                )
            else:
                # Insert new
                cursor.execute(
                    "INSERT INTO saved_places (name, display_name, latitude, longitude, last_used_at) VALUES (?, ?, ?, ?, ?)",
                    (name.strip(), display_name, latitude, longitude, now)
                )
            conn.commit()
            logger.info(f"Saved place cached: '{name}' at ({latitude}, {longitude})")
    except Exception as e:
        logger.error(f"Error saving place: {e}")


@tool(name="lookup_coordinates")
def lookup_coordinates(
    location_query: str,
    current_lat: float = None,
    current_lon: float = None,
    home_lat: float = None,
    home_lon: float = None
) -> str:
    """
    Find GPS coordinates with smart disambiguation.
    Uses proximity to current/home location to pick the best match.
    
    - location_query: The search string (e.g., "Walmart", "CVS near downtown").
    - current_lat, current_lon: User's current GPS location (optional, highest priority for proximity).
    - home_lat, home_lon: User's home location (optional, fallback for proximity).
    
    Returns a JSON string with latitude and longitude of the best match.
    """
    if not location_query or not location_query.strip():
        return "Error: Empty location query."
    
    query_clean = location_query.strip()
    logger.info(f"Looking up coordinates for: {query_clean}")
    
    # Determine reference location for proximity (prefer current, fall back to home)
    ref_lat = current_lat if current_lat is not None else home_lat
    ref_lon = current_lon if current_lon is not None else home_lon
    
    # 1. Check saved places cache first (only for simple place names)
    # Extract the main place name (first word or before "near")
    simple_name = query_clean.split(" near ")[0].split(",")[0].strip()
    saved = _get_saved_place(simple_name)
    if saved:
        logger.info(f"Found cached location for '{simple_name}': {saved}")
        # Update usage count
        _save_place(simple_name, saved["latitude"], saved["longitude"], saved.get("display_name"))
        return json.dumps({"latitude": saved["latitude"], "longitude": saved["longitude"]})
    
    # 2. Query Nominatim with limit=5 to get multiple candidates
    url = "https://nominatim.openstreetmap.org/search"
    params = {'q': query_clean, 'format': 'json', 'limit': 5, 'addressdetails': 1}
    headers = {'User-Agent': NOMINATIM_USER_AGENT}
    
    try:
        response = requests.get(url, params=params, headers=headers, timeout=10)
        response.raise_for_status()
        candidates = response.json()
        
        if not candidates:
            return "Error: Location not found."
        
        # 3. If we have a reference location, score by proximity
        if ref_lat is not None and ref_lon is not None:
            for candidate in candidates:
                cand_lat = float(candidate['lat'])
                cand_lon = float(candidate['lon'])
                candidate['_distance'] = _haversine_distance(ref_lat, ref_lon, cand_lat, cand_lon)
            
            # Sort by distance (closest first)
            candidates.sort(key=lambda x: x['_distance'])
            best = candidates[0]
            logger.info(f"Selected closest location: {best.get('display_name', 'Unknown')} ({best['_distance']:.1f} km away)")
        else:
            # No reference location, use first result (Nominatim's default ranking)
            best = candidates[0]
            logger.info(f"No reference location, using first result: {best.get('display_name', 'Unknown')}")
        
        lat = float(best['lat'])
        lon = float(best['lon'])
        display_name = best.get('display_name', '')
        
        # 4. Cache this location for future use
        _save_place(simple_name, lat, lon, display_name)
        
        return json.dumps({"latitude": lat, "longitude": lon})
        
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
