import sqlite3
from contextlib import contextmanager

DB_FILE = "assistant_memory.db"

@contextmanager
def get_db_connection():
    """
    Context manager for database connection.
    Automatically handles commits and closing the connection.
    """
    
    conn = sqlite3.connect(DB_FILE)
    # Enable accessing columns by name (row['column_name'])
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    except Exception:
        conn.rollback()
        raise
    else:
        conn.commit()
    finally:
        conn.close()