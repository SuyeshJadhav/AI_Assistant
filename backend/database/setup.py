import sqlite3
from database.connection import DB_FILE

def initialize_memory():
    """
    Sets up database and creates necessary tables if they don't exist.
    This function acts as the initial setup for the assistant's long-term memory.
    """    
    with sqlite3.connect(DB_FILE) as conn:
        cursor = conn.cursor()
        
        # --- ORIGINAL TABLES ---
        
        # Table 1: General memory (facts)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS memory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                entity TEXT NOT NULL,
                attribute TEXT NOT NULL,
                value TEXT NOT NULL,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(entity, attribute)
            )
        ''')
        
        # Table 2: To-do items
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS todos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP
            )
        ''')
        
        # Table 3: Location-based reminders
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS location_reminders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task TEXT NOT NULL,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                radius INTEGER DEFAULT 500,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                triggered_at TIMESTAMP
            )
        ''')
        
        # Table 4: User profile information
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_profile (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                source TEXT DEFAULT 'user_direct',
                confidence REAL DEFAULT 1.0,
                last_verified_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # --- NEW ADVANCED FEATURE TABLES ---
        
        # Table 5: Conversation history (for multi-turn memory)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                user_message TEXT NOT NULL,
                assistant_message TEXT NOT NULL,
                summary TEXT,
                topics TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Table 6: Time-based reminders (for mobile notifications)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS time_reminders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                remind_at TIMESTAMP NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                notification_sent INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                triggered_at TIMESTAMP
            )
        ''')
        
        # Table 7: User corrections (for learning)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS corrections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                original_response TEXT NOT NULL,
                user_correction TEXT NOT NULL,
                context TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Table 8: Notification history (to avoid duplicate notifications)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS notification_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                notification_type TEXT NOT NULL,
                content TEXT NOT NULL,
                sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Table 8: User preferences and settings
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Table 9: Saved places for location disambiguation
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS saved_places (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                display_name TEXT,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                usage_count INTEGER DEFAULT 1,
                last_used_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Index for faster saved_places queries by name
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_saved_places_name 
            ON saved_places(LOWER(name))
        ''')
        
        # --- CREATE INDEXES FOR BETTER PERFORMANCE ---
        
        # Index for faster todo queries
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_todos_status 
            ON todos(status)
        ''')
        
        # Index for faster location queries
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_location_status 
            ON location_reminders(status)
        ''')
        
        # Index for faster time reminder queries
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_time_reminders_status_time 
            ON time_reminders(status, remind_at)
        ''')
        
        # Index for faster conversation queries
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_conversations_session 
            ON conversations(session_id)
        ''')
        
        conn.commit()
    
    print("✅ Memory database initialized with all tables.")
    print("   - memory (facts)")
    print("   - todos")
    print("   - location_reminders")
    print("   - time_reminders")
    print("   - user_profile")
    print("   - conversations")
    print("   - corrections")
    print("   - notification_history")
    print("   - user_settings")
    print("   - saved_places")