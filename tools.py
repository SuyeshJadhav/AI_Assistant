import datetime
import json
import sqlite3
import requests
from typing import Optional

from database.connection import get_db_connection
from archive.helper import normalize_entity

DB_FILE = 'assistant_memory.db'

# --- Tool 1: Remember Fact ---
def remember_fact(entity: str, attribute: str, value: str) -> str:
    """Stores a specific fact about an entity.

    Args:
        entity (str): The main subject (e.g. 'my car', 'John')
        attribute (str): The property to remember (e.g. 'color', 'age')
        value (str): The value to store (e.g. 'red', '30')

    Returns:
        str: A confirmation message.
    """
    normalized_entity = normalize_entity(entity)
    sql = "INSERT OR REPLACE INTO memory (entity, attribute, value, created_at) VALUES (?, ?, ?, ?)"
    timestamp = datetime.datetime.now()

    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, (normalized_entity, attribute.lower(), value, timestamp))
            conn.commit()
        return f"Okay, I've remembered that '{attribute}' of '{entity}' is '{value}'."
    except Exception as e:
        return f"Sorry, error remembering that: {e}"

# --- Tool 2: Recall Fact ---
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
        print(f"Error recalling fact: {e}")
        return None

# --- Tool 3: Add To-Do ---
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
        print(f"Database error adding todo: {e}")
        return f"Sorry, I had an error adding the task: {e}"

# --- Tool 4: Get To-Dos ---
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
        print(f"Database error retrieving todos: {e}")
        return []

# --- Tool 5: Complete To-Do ---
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
        print(f"Database error completing todo: {e}")
        return f"Sorry, I couldn't update your to-do list right now: {e}"

# --- Tool 6: Add Location-Based Reminders ---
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
        print(f"Database error adding location reminder: {e}")
        return f"Error adding location reminder: {e}"

# --- Tool 7: Lookup Coordinates ---
def lookup_coordinates(location_query: str) -> str:
    """
    Find the GPS latitude and longitude for a search query.
    - location_query: The full search string (e.g., "Food Lion near Crab Orchard, Raleigh, NC").
    Returns a JSON string of the coordinates or an error message.
    """
    if not location_query or not location_query.strip():
        return "Error: Empty location query."

    print(f"[Tool Call] Looking up coordinates for: {location_query}")
    url = "https://nominatim.openstreetmap.org/search"
    params = {'q': location_query, 'format': 'json', 'limit': 1}
    headers = {'User-Agent': 'LocalAIAssistant/1.0'}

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

# --- Tool 8: Update User Profile ---
def update_user_profile(key: str, value: str, source: str = 'user_direct', confidence: float = 1.0) -> str:
    """
    Add or update a single fact about the user in their profile.
    """
    now = datetime.datetime.now()
    sql = """
        INSERT OR REPLACE INTO user_profile 
            (key, value, source, confidence, last_verified_at, created_at, last_updated)
        VALUES 
            (?, ?, ?, ?, ?, 
            COALESCE((SELECT created_at FROM user_profile WHERE key = ?), ?), 
            ?)
    """

    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, (key.strip(), value.strip(), source, confidence, now, key.strip(), now, now))
            conn.commit()
        return f"Profile updated: '{key}' is now '{value}'."
    except Exception as e:
        print(f"Database error updating profile: {e}")
        return f"Error updating user profile: {e}"

# --- Tool 9: Retrieve All Profile Facts ---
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
        print(f"Error retrieving user profile: {e}")
        return facts

# --- Tool 10: Verify Fact ---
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
        print(f"Database error verifying fact: {e}")
        return f"Database error verifying fact: {e}"