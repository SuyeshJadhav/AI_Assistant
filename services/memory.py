"""
Memory Manager - Semantic search and memory storage.
In CLOUD_MODE, this is disabled to save memory on Render free tier.
"""
import json
from datetime import datetime
from typing import Optional

import config
from config import DB_FILE, DEFAULT_MEMORY_RESULTS, ENABLE_SEMANTIC_MEMORY
from database.connection import get_db_connection
from utils.logger import server_logger as logger


class MemoryManager:
    """
    Combines SQLite for structured data with ChromaDB for semantic search.
    In cloud mode, semantic search is disabled to save memory.
    """
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self.db_file = DB_FILE
        self._semantic_enabled = ENABLE_SEMANTIC_MEMORY
        
        if self._semantic_enabled:
            # Only import heavy dependencies if semantic memory is enabled
            try:
                import chromadb
                from chromadb.config import Settings
                from sentence_transformers import SentenceTransformer
                
                self.chroma_client = chromadb.Client(Settings(
                    persist_directory=config.CHROMA_DB_PATH,
                    anonymized_telemetry=False
                ))
                
                self.memory_collection = self.chroma_client.get_or_create_collection(
                    name=config.CHROMA_COLLECTION_NAME,
                    metadata={"description": "Semantic search memory"}
                )
                
                logger.info("[MemoryManager] Loading embedding model...")
                self.embedding_model = SentenceTransformer(config.EMBEDDING_MODEL)
                logger.info("[MemoryManager] Embedding model loaded.")
            except Exception as e:
                logger.warning(f"[MemoryManager] Failed to initialize semantic memory: {e}")
                self._semantic_enabled = False
        else:
            logger.info("[MemoryManager] Semantic memory disabled (CLOUD_MODE)")
            self.chroma_client = None
            self.memory_collection = None
            self.embedding_model = None

        self._initialized = True

    def add_semantic_memory(self, text: str, metadata: Optional[dict] = None):
        if not self._semantic_enabled:
            return None  # Skip in cloud mode
            
        if metadata is None:
            metadata = {}
        metadata['timestamp'] = datetime.now().isoformat()
        memory_id = f"mem_{datetime.now().timestamp()}"

        self.memory_collection.add(
            documents=[text],
            metadatas=[metadata],
            ids=[memory_id]
        )
        return memory_id

    def search_memories(self, query: str, n_results: int = DEFAULT_MEMORY_RESULTS) -> list:
        if not self._semantic_enabled:
            return []  # Return empty in cloud mode
            
        if not query or not query.strip():
            return []

        if n_results <= 0:
            n_results = 5

        collection_count = self.memory_collection.count()
        if collection_count == 0:
            return []

        results = self.memory_collection.query(
            query_texts=[query],
            n_results=min(n_results, collection_count)
        )

        memories = []
        if results['documents'] and results['documents'][0]:
            for i, doc in enumerate(results['documents'][0]):
                memories.append({
                    'content': doc,
                    'metadata': results['metadatas'][0][i] if results['metadatas'] else {},
                    'distance': results['distances'][0][i] if results['distances'] else None
                })
        return memories

    def get_context_for_query(self, query: str, max_memories: int = DEFAULT_MEMORY_RESULTS) -> str:
        """Get relevant context from both structured and semantic memory."""
        semantic_memories = self.search_memories(query, n_results=max_memories)
        profile_data = self._get_profile_data()

        context_parts = []

        if profile_data:
            context_parts.append("**USER PROFILE**")
            for key, value in profile_data.items():
                context_parts.append(f"- {key}: {value}")

        if semantic_memories:
            context_parts.append("\n**RELEVANT MEMORIES**")
            for i, mem in enumerate(semantic_memories):
                context_parts.append(f"{i}. {mem['content']}")

        return "\n".join(context_parts)

    def _get_profile_data(self) -> dict:
        """Fetch user profile from SQLite."""
        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT key, value FROM user_profile")
                rows = cursor.fetchall()
                return {row['key']: row['value'] for row in rows}
        except Exception as e:
            logger.error(f"[Memory] Error fetching profile: {e}")
            return {}

    def consolidate_memory(self):
        """Use LLM to consolidate similar memories."""
        if not self._semantic_enabled:
            return "Semantic memory disabled in cloud mode."
        return "Memory consolidation not available."

    def export_memory_snapshot(self, filepath: str = "memory_backup.json"):
        """Export all memories for backup."""
        if not self._semantic_enabled:
            return "Semantic memory disabled in cloud mode."
            
        all_data = self.memory_collection.get()

        with get_db_connection() as conn:
            cursor = conn.cursor()
            tables = ['user_profile', 'memory', 'todos']
            structured_data = {}
            for table in tables:
                try:
                    cursor.execute(f"SELECT * FROM {table}")
                    structured_data[table] = [dict(row) for row in cursor.fetchall()]
                except:
                    structured_data[table] = []

        snapshot = {
            'timestamp': datetime.now().isoformat(),
            'semantic_memory': all_data,
            'structured_data': structured_data
        }

        with open(filepath, 'w') as f:
            json.dump(snapshot, f, indent=2)

        return f"Snapshot saved to {filepath}"


# Create singleton instance
memory_manager = MemoryManager()