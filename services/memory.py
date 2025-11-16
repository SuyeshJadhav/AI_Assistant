import chromadb
import json
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from datetime import datetime
from typing import Optional

from config import CHROMA_DB_PATH, CHROMA_COLLECTION_NAME, EMBEDDING_MODEL, DB_FILE, DEFAULT_MEMORY_RESULTS
from database.connection import get_db_connection
from services.llm import ask_llm
from utils.performance import cache


class MemoryManager:
    """
    Combines SQLite for structured data with ChromaDB for semantic search.
    """
    _instance = None  # Singleton instance
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
            
        self.db_file = DB_FILE
        
        self.chroma_client = chromadb.Client(Settings(
            persist_directory=CHROMA_DB_PATH,
            anonymized_telemetry=False
        ))
        
        self.memory_collection = self.chroma_client.get_or_create_collection(
            name=CHROMA_COLLECTION_NAME,
            metadata={"description": "Semantic search memory for the personal assistant"}
        )
        
        print("[MemoryManager] Loading embedding model...")
        self.embedding_model = SentenceTransformer(EMBEDDING_MODEL)
        print("[MemoryManager] Embedding model loaded.")
        
        self._initialized = True

    def add_semantic_memory(self, text: str, metadata: Optional[dict] = None):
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
    
    @cache(ttl_seconds=180)  # Cache search results for 3 minutes
    def search_memories(self, query: str, n_results: int = DEFAULT_MEMORY_RESULTS) -> list:
        # Add validation
        if not query or not query.strip():
            return []
        
        if n_results <= 0:
            n_results = 5
        
        # Check if collection has any documents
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
                if mem['metadata']:
                    meta_str = ", ".join([f"{k}: {v}" for k, v in mem['metadata'].items() if k != 'timestamp'])
                    if meta_str:
                        context_parts.append(f"   ({meta_str})")
        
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
            print(f"[Memory] Error fetching profile: {e}")
            return {}

    def consolidate_memory(self):
        """Use LLM to consolidate similar memories."""
        all_results = self.memory_collection.get()
        if not all_results['documents'] or len(all_results['documents']) < 10:
            return "Not enough memories to consolidate."
        
        prompt = f"""
        Review these memories. Merge duplicates into single facts.
        Memories: {json.dumps(all_results['documents'][:20])}
        Return JSON array of consolidated facts.
        """
        response = ask_llm([{'role': 'user', 'content': prompt}], model="llama3.2")
        return "Memory consolidation complete (Simulation)."

    def export_memory_snapshot(self, filepath: str = "memory_backup.json"):
        """Export all memories for backup."""
        all_data = self.memory_collection.get()
        
        with get_db_connection() as conn:
            cursor = conn.cursor()
            tables = ['user_profile', 'memory', 'todos']
            structured_data = {}
            for table in tables:
                cursor.execute(f"SELECT * FROM {table}")
                structured_data[table] = [dict(row) for row in cursor.fetchall()]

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