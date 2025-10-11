import sqlite3
import datetime

DB_FILE = 'assistant_memory.db'

def initialize_memory():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('''
                   CREATE TABLE IF NOT EXISTS memory (
                       id INTEGER PRIMARY KEY AUTOINCREMENT,
                       key TEXT NOT NULL UNIQUE,
                       value TEXT NOT NULL,
                       created_at TIMESTAMP NOT NULL   
				   )
                   ''')
    conn.commit()
    conn.close()

def remember_fact(key: str, value: str) -> str:
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        timestamp = datetime.datetime.now()
        cursor.execute('''
                       INSERT OR REPLACE INTO memory (key, value, created_at)
                       VALUES (?, ?, ?)
                       ''', (key.lower(), value, timestamp))
        conn.commit()
        conn.close()
        return f"Okay, I've remembered that '{key}' is '{value}'."
    except sqlite3.Error as e:
        return f"Sorry, I had an error remembering that: {e}"

def recall_fact(key: str) -> str | None:
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT value FROM memory WHERE key = ?", (key.lower(),))
    result = cursor.fetchone()
    conn.close()
    return result[0] if result else None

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
    