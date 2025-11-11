import chromadb
import json
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from datetime import datetime
from database.connection import DB_FILE, get_db_connection
from services.llm import ask_llm
from typing import Optional


class MemoryManager:
    """
    Combines SQLite for structured data with ChromaDB for semantic search.
    """
    def __init__(self):
        self.db_file = DB_FILE
        
        self.chroma_client = chromadb.Client(Settings(
            persist_directory="./chroma_db",
            anonymized_telemetry=False
        ))
        
        self.memory_collection = self.chroma_client.get_or_create_collection(
            name="assistant_memory",
            metadata={"description": "Semantic search memory for the personal assistant"}
        )
        
        print("[MemoryManager] Loading embedding model...")
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        print("[MemoryManager] Embedding model loaded.")
    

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
    
    def search_memories(self, query: str, n_results: int = 5) -> list:
        results = self.memory_collection.query(
            query_texts=[query],
            n_results=n_results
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

    # --- NEWLY RESTORED METHODS ---

    def get_context_for_query(self, query: str, max_memories: int = 5) -> str:
        """Get relevant context from both structured and semantic memory."""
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
                    # Filter out technical metadata for cleaner context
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
        # Using the new service
        response = ask_llm([{'role': 'user', 'content': prompt}], model="llama3.2")
        return "Memory consolidation complete (Simulation)."

    def export_memory_snapshot(self, filepath: str = "memory_backup.json"):
        """Export all memories for backup."""
        all_data = self.memory_collection.get()
        
        with get_db_connection() as conn:
            cursor = conn.cursor()
            # Fetch all tables
            tables = ['user_profile', 'memory', 'todos']
            structured_data = {}
            for table in tables:
                cursor.execute(f"SELECT * FROM {table}")
                # Convert row objects to dicts
                structured_data[table] = [dict(row) for row in cursor.fetchall()]

        snapshot = {
            'timestamp': datetime.now().isoformat(),
            'semantic_memory': all_data,
            'structured_data': structured_data
        }
        
        with open(filepath, 'w') as f:
            json.dump(snapshot, f, indent=2)
        
        return f"Snapshot saved to {filepath}"