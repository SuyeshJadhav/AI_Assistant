import chromadb
from chromadb.config import Settings
import sqlite3
from datetime import datetime
from sentence_transformers import SentenceTransformer
import json
from database.setup import initialize_memory

DB_FILE = 'assistant_memory.db'

def migrate_existing_data():
    """
    Adds new columns to existing tables if needed.
    This is safe to run multiple times - it only adds columns that don't exist.
    """
    with sqlite3.connect(DB_FILE) as conn:
        cursor = conn.cursor()
        
        # Add completed_at to todos if it doesn't exist
        try:
            cursor.execute('''
                ALTER TABLE todos 
                ADD COLUMN completed_at TIMESTAMP
            ''')
            print("✅ Added 'completed_at' column to todos table")
        except sqlite3.OperationalError:
            pass  # Column already exists
        
        # Add triggered_at to location_reminders if it doesn't exist
        try:
            cursor.execute('''
                ALTER TABLE location_reminders 
                ADD COLUMN triggered_at TIMESTAMP
            ''')
            print("✅ Added 'triggered_at' column to location_reminders table")
        except sqlite3.OperationalError:
            pass  # Column already exists
        
        conn.commit()

def get_database_stats():
    """
    Returns statistics about the database for debugging/monitoring.
    """
    stats = {}
    
    with sqlite3.connect(DB_FILE) as conn:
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
    
    return stats

def cleanup_old_data(days_to_keep: int = 90):
    """
    Remove old data to keep the database size manageable.
    
    Args:
        days_to_keep: Keep data from the last N days
    """
    from datetime import datetime, timedelta
    
    cutoff_date = datetime.now() - timedelta(days=days_to_keep)
    
    with sqlite3.connect(DB_FILE) as conn:
        cursor = conn.cursor()
        
        # Delete old completed todos
        cursor.execute("""
            DELETE FROM todos 
            WHERE status = 'complete' 
            AND completed_at < ?
        """, (cutoff_date.isoformat(),))
        deleted_todos = cursor.rowcount
        
        # Delete old triggered location reminders
        cursor.execute("""
            DELETE FROM location_reminders 
            WHERE status = 'triggered' 
            AND triggered_at < ?
        """, (cutoff_date.isoformat(),))
        deleted_reminders = cursor.rowcount
        
        # Delete old conversations (keep summaries)
        cursor.execute("""
            DELETE FROM conversations 
            WHERE timestamp < ? 
            AND summary IS NOT NULL
        """, (cutoff_date.isoformat(),))
        deleted_conversations = cursor.rowcount
        
        # Delete old notifications
        cursor.execute("""
            DELETE FROM notification_history 
            WHERE sent_at < ?
        """, (cutoff_date.isoformat(),))
        deleted_notifications = cursor.rowcount
        
        conn.commit()
    
    print(f"🧹 Cleanup complete:")
    print(f"   - Deleted {deleted_todos} old completed todos")
    print(f"   - Deleted {deleted_reminders} old triggered reminders")
    print(f"   - Deleted {deleted_conversations} old conversations")
    print(f"   - Deleted {deleted_notifications} old notifications")

def vacuum_database():
    """
    Optimize the database by reclaiming unused space.
    Should be run after cleanup_old_data().
    """
    with sqlite3.connect(DB_FILE) as conn:
        conn.execute("VACUUM")
    print("✅ Database optimized (VACUUM completed)")

def get_context_for_query(self, query: str, max_memories: int = 5) -> str:
    """Get relevant context from both structured and semantic memory.

    Args:
        query (str): User's query
        max_memories (int, optional): Maximum number of memories to retrieve. Defaults to 5.

    Returns:
        str: Formatted context string
    """
    
    # 1. Get semantic memories 
    semantic_memories = self.search_memories(query, n_results=max_memories)
    
    # 2. Get structured profile data
    profile_data = self._get_profile_data()
    
    # 3. Format context
    context_parts = []
    
    if profile_data:
        context_parts.append("**USER PROFILE**")
        for key, value in profile_data.items():
            context_parts.append(f"- {key}: {value}")
        
    if semantic_memories:
        context_parts.append("\n**RELEVANT MEMORIES**")
        for i, mem in enumerate(semantic_memories):
            context_parts.append(f"{i}. {mem['content']}")
            if mem['metadata']:
                meta_str = ", ".join([f"{k}: {v}" for k, v in mem['metadata'].items() if k != 'timestamp'])
                if meta_str:
                    context_parts.append(f"   ({meta_str})")
    
    return "\n".join(context_parts)

def _get_profile_data(self) -> dict:
    """Fetch user profile from SQLite."""
    try:
        with sqlite3.connect(self.db_file) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT key, value FROM user_profile")
            rows = cursor.fetchall()
            return {row[0]: row[1] for row in rows}
    except sqlite3.Error as e:
        return {}

def consolidate_memory(self):
    """
    Use LLM to consolidate similar memories and remove redundancies.
    This can be run periodically.
    """
    from archive.helper import ask_llm
    
    # Get all memories
    all_results = self.memory_collection.get()
    
    if not all_results['documents'] or len(all_results['documents']) < 10:
        return "Not enough memories to consolidate."
    
    # Group similar memories using embeddings
    
    
    # Use LLM to summarize and merge
    consolidation_prompt = """
    Review these memories and identify duplicates or very similar information.
    Merge them into consolidated facts.
    
    Memories:
    {json.dumps(all_results['documents'][:20], indent=2)}
    
    Return consolidated memories as JSON array.
    """
    
    messages = [{'role': 'user', 'content': consolidation_prompt}]
    response = ask_llm(messages, model="llama3.2")
    
    # Parse and store consolidated memories
    
    return "Memory consolidation complete."

def export_memory_snapshot(self, filepath: str = "memory_backup.json"):
    """Export all memories for backup."""
    # Get all data from ChromaDB
    all_data = self.memory_collection.get()
    
    # SQLite data
    with sqlite3.connect(self.db_file) as conn:
        cursor = conn.cursor()
        
        # Profile data
        cursor.execute("SELECT * FROM user_profile")
        profile = cursor.fetchall()
        
        # Facts
        cursor.execute("SELECT * FROM memory")
        facts = cursor.fetchall()
        
        # To-dos
        cursor.execute("SELECT * FROM todos")
        todos = cursor.fetchall()
    
    snapshot = {
        'timestamp': datetime.now().isoformat(),
        'semantic_memory': {
            'documents': all_data['documents'],
            'metadatas': all_data['metadatas'],
            'ids': all_data['ids']
        },
        'structured_data': {
            'profile': profile,
            'facts': facts,
            'todos': todos
        }
    }
    
    with open(filepath, 'w') as f:
        json.dump(snapshot, f, indent=2)
    
    return f"Memory snapshot saved to {filepath}"

if __name__ == "__main__":
    # Initialize the database
    initialize_memory()
    
    # Run migrations (safe to run multiple times)
    migrate_existing_data()
    
    # Show current stats
    print("\n📊 Database Statistics:")
    stats = get_database_stats()
    for table, count in stats.items():
        print(f"   {table}: {count} records")
    
    # Example: Clean up old data (uncomment to use)
    # cleanup_old_data(days_to_keep=90)
    # vacuum_database()
