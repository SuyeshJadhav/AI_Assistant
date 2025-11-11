import sqlite3
from database.connection import get_db_connection

def migrate_existing_data():
    """
    Adds new columns to existing tables if needed.
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        migrations = [
            ("todos", "completed_at", "TIMESTAMP"),
            ("location_reminders", "triggered_at", "TIMESTAMP")
        ]
        
        for table, column, type_def in migrations:
            try:
                cursor.execute(f'ALTER TABLE {table} ADD COLUMN {column} {type_def}')
                print(f"[Migration] Added '{column}' to {table}.")
            except sqlite3.OperationalError:
                pass # Column exists