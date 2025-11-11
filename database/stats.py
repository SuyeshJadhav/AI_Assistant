from database.connection import get_db_connection

def get_database_stats():
    """
    Returns statistics about the database for debugging/monitoring.
    """
    stats = {}
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            # Get table names
            cursor.execute("""
                SELECT name FROM sqlite_master 
                WHERE type='table' 
                ORDER BY name
            """)
            tables = [row[0] for row in cursor.fetchall()]
            
            # Count rows in each table
            for table in tables:
                cursor.execute(f"SELECT COUNT(*) FROM {table}")
                count = cursor.fetchone()[0]
                stats[table] = count
                
    except Exception as e:
        print(f"[Stats] Error fetching database stats: {e}")
        return {"error": str(e)}
    
    return stats