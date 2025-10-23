import sqlite3
import datetime
from helper import normalize_entity

DB_FILE = 'assistant_memory.db'

def initialize_memory():
    """
        Sets up database and creates necessary tables if they don't exist.
        This function acts as the initial setup for the assistant's long-term memory.
    """    
    with sqlite3.connect(DB_FILE) as conn:
        cursor = conn.cursor()
        cursor.execute('''
                    CREATE TABLE IF NOT EXISTS memory (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        entity TEXT NOT NULL, -- The main "thing"  (e.g. 'my car)
                        attribute TEXT NOT NULL, -- A property of the thing (e.g. 'color')
                        value TEXT NOT NULL, -- The value of the property (e.g. 'blue')
                        created_at TIMESTAMP NOT NULL,
                        UNIQUE(entity, attribute) -- Ensure we don't store the same property twice
                    )
                    ''')
        
        # Add a table for to-do items
        cursor.execute('''
                    CREATE TABLE IF NOT EXISTS todos (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        task TEXT NOT NULL,
                        status TEXT NOT NULL DEFAULT 'pending',
                        created_at TIMESTAMP NOT NULL
                    )
                    ''')
                
def remember_fact(entity: str, attribute: str, value: str) -> str:
    """Saves or updates a structured fact (entity, attribute, value) in the 'memory' table.

    Args:
        entity (str): The main "thing" the user is referring to.
        attribute (str): A property of the entity.
        value (str): The value of the attribute.
    Returns:
        str: A confirmation message indicating the fact was remembered or an error message.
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

def recall_fact(entity: str, attribute: str) -> str | None:
    """Retrieves a fact's value by its entity and attribute from the 'memory' table.
    For example, find the 'value' where entity = 'my car' and attribute = 'color'.

    Args:
        entity (str): The main "thing" the user is referring to.
        attribute (str): A property of the entity.

    Returns:
        str | None: The value associated with the entity and attribute, or None if not found.
    """ 
    
    normalized_entity = normalize_entity(entity)
    
    sql = "SELECT value FROM memory WHERE entity = ? AND attribute = ?"
    
    with sqlite3.connect(DB_FILE) as conn:
        cursor = conn.cursor()
        cursor.execute(sql, (normalized_entity, attribute.lower()))
    
        # Fetch the first matching record
        result = cursor.fetchone()      
        return result[0] if result else None

def add_todo(task: str) -> str:
    """Adds a new task to the 'todos' table.


    Args:
        task (str): The task description to be added to the to-do list.

    Returns:
        str: A confirmation message indicating the task was added.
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

def get_todos() -> list[str]:
    """Retrieves all 'pending' tasks from the 'todos' table.

    Returns:
        list[str]: A list of 'pending' task descriptions.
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

def complete_todo(task: str) -> str:
    """Marks a 'pending' task as 'complete' in the database."""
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

if __name__ == "__main__":
    print("Testing new memory module...")
    initialize_memory()
    
    # Store a structured fact
    print(remember_fact("my car", "color", "blue"))
    print(remember_fact("my car", "make", "Toyota"))
    
    # Recall the fact
    color = recall_fact("my car", "color")
    print(f"Recalling my car's color: {color}") # Should be 'blue'

    make = recall_fact("my car", "make")
    print(f"Recalling my car's make: {make}") # Should be 'Toyota'

    engine = recall_fact("my car", "engine size")
    print(f"Recalling my car's engine size: {engine}") # Should be None

    print("Test complete.")
    