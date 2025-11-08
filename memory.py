import sqlite3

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
                        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE(entity, attribute) -- Ensure we don't store the same property twice
                    )
                    ''')
        
        # Add a table for to-do items
        cursor.execute('''
                    CREATE TABLE IF NOT EXISTS todos (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        task TEXT NOT NULL,
                        status TEXT NOT NULL DEFAULT 'pending',
                        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                    )
                    ''')
        
        # Add a table for location based reminders
        cursor.execute('''
                    CREATE TABLE IF NOT EXISTS location_reminders (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        task TEXT NOT NULL,
                        latitude REAL NOT NULL,
                        longitude REAL NOT NULL,
                        radius INTEGER DEFAULT 500, -- in meters
                        status TEXT NOT NULL DEFAULT 'pending'
                    )
                    ''')
        # Add a table for user profile information
        cursor.execute('''
                    CREATE TABLE IF NOT EXISTS user_profile (
                        key TEXT PRIMARY KEY,
                        value TEXT NOT NULL,
                        last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                    ''')
        
        conn.commit()
    print("Memory database initialized.")