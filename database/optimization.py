"""
Database optimization utilities.
Creates indexes and optimizes queries.
"""

from database.connection import get_db_connection
from utils.logger import database_logger as logger


def create_indexes():
    """
    Create database indexes for frequently queried columns.
    Improves query performance significantly.
    """
    indexes = [
        # Memory table indexes
        ("idx_memory_entity", "memory", "entity"),
        ("idx_memory_attribute", "memory", "attribute"),
        ("idx_memory_entity_attribute", "memory", "entity, attribute"),
        
        # Todos table indexes
        ("idx_todos_status", "todos", "status"),
        ("idx_todos_created", "todos", "created_at"),
        
        # User profile indexes
        ("idx_profile_key", "user_profile", "key"),
        ("idx_profile_verified", "user_profile", "last_verified_at"),
        
        # Conversations indexes
        ("idx_conversations_session", "conversations", "session_id"),
        ("idx_conversations_timestamp", "conversations", "timestamp"),
        
        # Location reminders indexes
        ("idx_location_completed", "location_reminders", "completed"),
        
        # Interaction log indexes (for personalization)
        ("idx_interaction_session", "interaction_log", "session_id"),
        ("idx_interaction_timestamp", "interaction_log", "timestamp"),
        ("idx_interaction_intent", "interaction_log", "intent"),
        
        # Learned preferences indexes
        ("idx_preferences_confidence", "learned_preferences", "confidence"),
    ]
    
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        for index_name, table, columns in indexes:
            try:
                # Check if index exists
                cursor.execute(
                    "SELECT name FROM sqlite_master WHERE type='index' AND name=?",
                    (index_name,)
                )
                
                if cursor.fetchone() is None:
                    # Create index
                    sql = f"CREATE INDEX IF NOT EXISTS {index_name} ON {table}({columns})"
                    cursor.execute(sql)
                    logger.info(f"Created index: {index_name}")
                else:
                    logger.debug(f"Index already exists: {index_name}")
                    
            except Exception as e:
                logger.error(f"Failed to create index {index_name}: {e}")
        
        conn.commit()
    
    logger.info("Database indexes optimized")


def analyze_database():
    """
    Run ANALYZE to update query planner statistics.
    Should be run periodically for optimal performance.
    """
    try:
        with get_db_connection() as conn:
            conn.execute("ANALYZE")
            logger.info("Database analysis completed")
    except Exception as e:
        logger.error(f"Database analysis failed: {e}")


def get_query_plan(query: str) -> list:
    """
    Get the query execution plan for optimization analysis.
    
    Args:
        query: SQL query to analyze
    
    Returns:
        List of query plan steps
    """
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(f"EXPLAIN QUERY PLAN {query}")
            plan = cursor.fetchall()
            
            logger.debug(f"Query plan for: {query[:50]}...")
            for row in plan:
                logger.debug(f"  {dict(row)}")
            
            return [dict(row) for row in plan]
    except Exception as e:
        logger.error(f"Failed to get query plan: {e}")
        return []


def optimize_database():
    """
    Run all optimization routines.
    Should be called on startup or periodically.
    """
    logger.info("Starting database optimization...")
    
    create_indexes()
    analyze_database()
    
    # Get database size
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT page_count * page_size as size FROM pragma_page_count(), pragma_page_size()")
            size = cursor.fetchone()[0]
            logger.info(f"Database size: {size / 1024 / 1024:.2f} MB")
    except Exception as e:
        logger.error(f"Failed to get database size: {e}")
    
    logger.info("Database optimization completed")
