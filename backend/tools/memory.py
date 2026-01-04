"""
Memory tools - Fact storage and retrieval using SQL and vector memory.
"""

import datetime
from typing import Optional

from database.connection import get_db_connection
from utils.text import normalize_entity
from utils.logger import tools_logger as logger
from services.memory import memory_manager
from core.decorators import tool


@tool(name="remember_fact")
def remember_fact(entity: str, attribute: str, value: str) -> str:
    """
    Stores a specific fact in BOTH structured SQL and Semantic Vector memory.
    """    
    normalized_entity = normalize_entity(entity)
    timestamp = datetime.datetime.now()
    
    sql = "INSERT OR REPLACE INTO memory (entity, attribute, value, created_at) VALUES (?, ?, ?, ?)"
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, (normalized_entity, attribute.lower(), value, timestamp))
            
        # Write to ChromaDB (Semantic)
        memory_text = f"I remember that the {attribute} of {normalized_entity} is {value}."
        memory_manager.add_semantic_memory(
            text=memory_text,
            metadata={
                "type": "fact",
                "entity": normalized_entity,
                "attribute": attribute
            }
        )
        
        return f"Okay, I've remembered that '{attribute}' of '{entity}' is '{value}'."
    except Exception as e:
        return f"Sorry, error remembering that: {e}"


@tool(name="recall_fact")
def recall_fact(entity: str, attribute: str) -> Optional[str]:
    """
    Use this tool to retrieve a specific fact about an entity that was previously stored.
    - entity: The main subject you are asking about.
    - attribute: The specific property you want to know.
    Returns the stored fact or None if not found.
    """
    normalized_entity = normalize_entity(entity)
    sql = "SELECT value FROM memory WHERE entity = ? AND attribute = ? LIMIT 1"

    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, (normalized_entity, attribute.lower()))
            result = cursor.fetchone()
            return result[0] if result else None
    except Exception as e:
        logger.error(f"Error recalling fact: {e}")
        return None


@tool(name="recall_memory")
def recall_memory(query: str) -> str:
    """
    Searches long-term memory using ChromaDB.
    """
    try:
        logger.info(f"Searching semantic memory for: '{query}'")
        results = memory_manager.search_memories(query, n_results=5)
        
        if not results:
            return "No relevant past memories found."
        
        formatted_memories = "Found relevant memories:\n"
        for i, mem in enumerate(results):
            formatted_memories += f"{i+1}. {mem['content']}\n"
            
        return formatted_memories

    except Exception as e:
        return f"Error searching memory: {e}"
