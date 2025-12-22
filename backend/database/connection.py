import sqlite3
from contextlib import contextmanager
from config import DB_FILE

@contextmanager
def get_db_connection():
    """
    Context manager for database connection.
    Automatically handles commits and closing the connection.
    Optimized with performance settings.
    """
    
    conn = sqlite3.connect(DB_FILE, check_same_thread=False)
    
    # Performance optimizations
    conn.execute("PRAGMA journal_mode=WAL")  # Write-Ahead Logging for better concurrency
    conn.execute("PRAGMA synchronous=NORMAL")  # Faster writes with good safety
    conn.execute("PRAGMA cache_size=-64000")  # 64MB cache
    conn.execute("PRAGMA temp_store=MEMORY")  # Store temp tables in memory
    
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