import sqlite3
import datetime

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
                        key TEXT NOT NULL UNIQUE,
                        value TEXT NOT NULL,
                        created_at TIMESTAMP NOT NULL   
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
        
        
def remember_fact(key: str, value: str) -> str:
    """Saves or updates a key-value fact in the 'memory' table.

    Args:
        key (str): The key is basically 'what the user is referring to'.
        value (str): The value is the information about what the user wants to remember.
    Returns:
        str: A confirmation message indicating the fact was remembered or an error message.
    """    
    
    sql = "INSERT OR REPLACE INTO memory (key, value, created_at) VALUES (?, ?, ?)"
    timestamp = datetime.datetime.now()
    
    try:
        with sqlite3.connect(DB_FILE) as conn:
            cursor = conn.cursor()
            # If already 'key' exists, update it; otherwise, insert a new record.
            # Using '?' placeholders to prevent SQL injection
            cursor.execute(sql, (key.lower(), value, timestamp))
        return f"Okay, I've remembered that '{key}' is '{value}'."
    except sqlite3.Error as e:
        return f"Sorry, I had an error remembering that: {e}"

def recall_fact(key: str) -> str | None:
    """Retrieves a fact's value from the 'memory' table using its 'key'.

    Args:
        key (str): The key or identifier for the fact to be recalled.

    Returns:
        str | None: The value associated with the key, or None if not found.
    """    
    sql = "SELECT value FROM memory WHERE key = ?"
    
    with sqlite3.connect(DB_FILE) as conn:
        cursor = conn.cursor()
        cursor.execute(sql, (key.lower(),))
    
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
    
    with sqlite3.connect(DB_FILE) as conn:
        cursor = conn.cursor()
        timestamp = datetime.datetime.now()
        
        # Insert a new row into the 'todos' table with the task content and timestamp
        cursor.execute(sql, (task, timestamp))
    
    return f"Okay, I've added '{task}' to your to-do list."

def get_todos() -> list[str]:
    """Retrieves all 'pending' tasks from the 'todos' table.

    Returns:
        list[str]: A list of 'pending' task descriptions.
    """    
    sql = "SELECT task FROM todos WHERE status = 'pending' ORDER BY created_at ASC"
    
    with sqlite3.connect(DB_FILE) as conn:
        cursor = conn.cursor()
        # Select the 'task' column where the status is 'pending', ordered by creation time
        cursor.execute(sql)
    
        # Retrieves all matching rows as a list of tuples
        results = cursor.fetchall()
        # Return a simple list of task strings
        return [row[0] for row in results]

if __name__ == "__main__":
    print("Testing memory module...")
    initialize_memory()
    
    # Test remembering facts
    print(remember_fact("my cat's name", "Zelda"))
    print(remember_fact("my favorite color", "green"))
    
    # Test recalling facts
    cat_name = recall_fact("my cat's name")
    print(f"Recalling my cat's name: {cat_name}")
    
    car_name = recall_fact("my car's name")
    print(f"Recalling my car's name: {car_name}")
    print("Test complete.")
    