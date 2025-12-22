from datetime import datetime, timedelta
from config import CLEANUP_DAYS_TO_KEEP
from database.connection import get_db_connection

def cleanup_old_data(days_to_keep: int = CLEANUP_DAYS_TO_KEEP):
    """Remove old data to keep the database size manageable."""
    cutoff_date = datetime.now() - timedelta(days=days_to_keep)
    
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            queries = [
                ("DELETE FROM todos WHERE status = 'complete' AND completed_at < ?", (cutoff_date,)),
                ("DELETE FROM location_reminders WHERE status = 'triggered' AND triggered_at < ?", (cutoff_date,)),
                ("DELETE FROM conversations WHERE timestamp < ? AND summary IS NOT NULL", (cutoff_date,)),
                ("DELETE FROM corrections WHERE timestamp < ?", (cutoff_date,))
            ]
            
            for sql, params in queries:
                cursor.execute(sql, params)
                print(f"[Maintenance] Deleted {cursor.rowcount} rows.")
                
    except Exception as e:
        print(f"[Maintenance] Error during cleanup: {e}")

def vacuum_database():
    """Optimize the database by reclaiming unused space."""
    try:
        with get_db_connection() as conn:
            conn.execute("VACUUM")
        print("[Maintenance] Database optimized (VACUUM).")
    except Exception as e:
        print(f"[Maintenance] Error during VACUUM: {e}")