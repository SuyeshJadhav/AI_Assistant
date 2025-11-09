import datetime
import json
import sqlite3
import requests

from helper import normalize_entity

DB_FILE = 'assistant_memory.db'

# --- Tool 1: Remember Fact ---
def remember_fact(entity: str, attribute: str, value: str) -> str:
    """
    Use this tool to store a specific fact about an entity.
    - entity: The main subject (e.g. 'my car', 'John')
    - attribute: A property of the entity (e.g. 'color', 'age')
    - value: The data to be stored (e.g. 'red', 'January 1st')
    Returns a confirmation message.
    """    
    normalized_entity = normalize_entity(entity)
    
    sql = "INSERT OR REPLACE INTO memory (entity, attribute, value, created_at) VALUES (?, ?, ?, ?)"
    timestamp = datetime.datetime.now()
    
    try:
        with sqlite3.connect(DB_FILE) as conn:
            cursor = conn.cursor()
            # If already 'key' exists, update it; otherwise, insert a new record.
            # Using '?' placeholders to prevent SQL injection
            cursor.execute(sql, (normalized_entity, attribute.lower(), value, timestamp))
        return f"Okay, I've remembered that '{attribute}' of '{entity}' is '{value}'."
    except sqlite3.Error as e:
        return f"Sorry, I had an error remembering that: {e}"

# --- Tool 2: Recall Fact ---
def recall_fact(entity: str, attribute: str) -> str | None:
    """
    Use this tool to retrieve a specific fact about an entity that was previously stored.
    - entity: The main subject you are asking about.
    - attribute: The specific property you want to know.
    Returns the stored fact or a message if not found.
    """ 
    
    normalized_entity = normalize_entity(entity)
    
    sql = "SELECT value FROM memory WHERE entity = ? AND attribute = ?"
    
    with sqlite3.connect(DB_FILE) as conn:
        cursor = conn.cursor()
        cursor.execute(sql, (normalized_entity, attribute.lower()))
    
        # Fetch the first matching record
        result = cursor.fetchone()      
        return result[0] if result else None

# --- Tool 3: Add To-Do ---
def add_todo(task: str) -> str:
    """
    Use this tool to add a new task to the user's ongoing to-do list.
    - task: The full description of the task (e.g. 'Buy groceries', 'Call mom')
    Returns a confirmation message.
    """    
    sql = "INSERT INTO todos (task, created_at) VALUES (?, ?)"
    
    try:
        with sqlite3.connect(DB_FILE) as conn:
            cursor = conn.cursor()
            timestamp = datetime.datetime.now()
            
            # Insert a new row into the 'todos' table with the task content and timestamp
            cursor.execute(sql, (task, timestamp))
        return f"Okay, I've added '{task}' to your to-do list."
            
    except sqlite3.Error as e:
        print(f"Database error: {e}")
        return f"Sorry, I had an error adding the task: {e}"

# --- Tool 4: Get To-Dos ---
def get_todos() -> list[str]:
    """
    Use this tool to retrieve all 'pending' tasks from the user's to-do list.
    Returns a formatted list of tasks or a message if the list is empty.
    """    
    sql = "SELECT task FROM todos WHERE status = 'pending' ORDER BY created_at ASC"
    
    try:
        with sqlite3.connect(DB_FILE) as conn:
            cursor = conn.cursor()
            # Select the 'task' column where the status is 'pending', ordered by creation time
            cursor.execute(sql)
        
            # Retrieves all matching rows as a list of tuples
            tasks = [row[0] for row in cursor.fetchall()]
            return tasks
    except sqlite3.Error as e:
        print(f"Database error: {e}")
        return []

# --- Tool 5: Complete To-Do ---
def complete_todo(task: str) -> str:
    """
    Use this tool to mark a task on the to-do list as 'complete'.
    - task: The eact (or very similar) text of the task to be marked as complete.
	Returns a confirmation message.
	"""
    # We use 'LOWER(task)' to make the match case-insensitive
    sql = "UPDATE todos SET status = 'complete' WHERE LOWER(task) = ? AND status = 'pending'"
    try:
        with sqlite3.connect(DB_FILE) as conn:
            cursor = conn.cursor()
            # We use '%' wildcards to match partial phrases
            cursor.execute(sql, (task.lower(),))
            
            # check is row was actually updated
            if cursor.rowcount > 0:
                conn.commit()
                return f"Great, I've marked '{task}' as complete."
            else:
                return f"I couldn't find a pending to-do that matches '{task}'."
                      
    except sqlite3.Error as e:
        print(f"Database error: {e}")
        return f"Sorry, I couldn't update your to-do list right now."

# --- Tool 6: Add Location-Based Reminders ---
def add_location_reminder(task:str, latitude: float, longitude: float) -> str:
    """
    Use this tool to store a reminder that triggers at a specific location.
    - task: The full description of the task (e.g. 'get milk').
    - latitude: The latitude of the location.
    - longitude: The longitude of the location.
    Returns a confirmation message.
    """
    try:
        with sqlite3.connect(DB_FILE) as conn:
            cursor = conn.cursor()
            sql = "INSERT INTO location_reminders (task, latitude, longitude) VALUES (?, ?, ?)"
            cursor.execute(sql, (task, latitude, longitude))
        return f"Reminder saved: '{task}' at location ({latitude}, {longitude})."
    except sqlite3.Error as e:
        return f"Error adding location reminder: {e}"
    
# --- Tool 7: Get Location-Based Reminders ---
from typing import Optional

def lookup_coordinates(location_query: str) -> str:
    """
    Use this tool to find the GPS latitude and longitude for a search query.
    - location_query: The full search string (e.g., "Food Lion near Crab Orchard, Raleigh, NC").
    Returns a JSON string of the coordinates or an error.
    """
    print(f"[Tool Call] Looking up coordinates for: {location_query}")
    url = "https://nominatim.openstreetmap.org/search"
    params = {
        'q': location_query,
        'format': 'json',
        'limit': 1
    }
    headers = { 'User-Agent': 'LocalAIAssistant/1.0' }
    
    try:
        response = requests.get(url, params=params, headers=headers)
        response.raise_for_status()
        data = response.json()
        
        if data:
            lat = data[0]['lat']
            lon = data[0]['lon']
            # Return a JSON string, as this is what the agent expects to see
            return json.dumps({"latitude": float(lat), "longitude": float(lon)})
        else:
            return "Error: Location not found."
            
    except requests.exceptions.RequestException as e:
        return f"Error: Could not connect to location service: {e}"

def update_user_profile(key: str, value: str, source: str = 'user_direct', confidence: float = 1.0 ) -> str:
    """
    Use this tool to add or update a single fact about the user in their profile.
    - key: The unqiue name of the fact (e.g., 'job_title', 'son_name').
    - value: The data to be stored.
    - source: (Optional) How the fact was learned. Defaults to 'user_direct'.
    - confidence: (Optional) How
    This will overwrite any existing fact with the same key.
    Returns a confirmation message
    """
    try: 
        with sqlite3.connect(DB_FILE) as conn:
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
            cursor.execute(sql, (key.strip(), value.strip(), source, confidence, now, key.strip(), now))
            conn.commit()
        return f"Profile updated: '{key}' is now '{value}'."
    
    except sqlite3.Error as e:
        return f"Error updating user profile: {e}"

def retrieve_all_profile_facts() -> dict:
    """
    Fetches all key-value pairs from the user_profile table.
    This is used to "prime" the agent's brain.
    Returns a dictionary of dictionaries, where each key is the fact's key.
    """
    facts = {}
    try:
        with sqlite3.connect(DB_FILE) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            sql = "SELECT key, value, source, confidence, last_verified_at FROM user_profile"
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
    except sqlite3.Error as e:
        print(f"Error retrieving user profile: {e}")
        return facts