"""
Performance benchmark for AI Assistant.
Measures DB, LLM, Embedding, and Agent performance for resume metrics.
"""
import time
import statistics
import random
import string
import json
import os
from datetime import datetime, timedelta

from database.connection import get_db_connection

# ============================================================
# SETUP: Insert 1000 dummy records into each table
# ============================================================
def generate_dummy_data():
    print("Inserting 1000 dummy records into each table...")
    
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        # 1. user_profile - 1000 entries
        print("  -> user_profile...", end=" ", flush=True)
        for i in range(1000):
            key = f"benchmark_key_{i}"
            value = f"benchmark_value_{''.join(random.choices(string.ascii_letters, k=50))}"
            cursor.execute("""
                INSERT OR IGNORE INTO user_profile (key, value, source, confidence, last_verified_at, created_at, last_updated)
                VALUES (?, ?, 'benchmark', 0.5, ?, ?, ?)
            """, (key, value, datetime.now(), datetime.now(), datetime.now()))
        print("done")
        
        # 2. todos - 1000 entries
        print("  -> todos...", end=" ", flush=True)
        for i in range(1000):
            task = f"Benchmark task {i}: {''.join(random.choices(string.ascii_letters, k=100))}"
            cursor.execute("""
                INSERT INTO todos (task, status, created_at)
                VALUES (?, 'pending', ?)
            """, (task, datetime.now() - timedelta(days=random.randint(1, 365))))
        print("done")
        
        # 3. memory - 1000 entries  
        print("  -> memory...", end=" ", flush=True)
        for i in range(1000):
            entity = f"benchmark_entity_{i}"
            attribute = f"attribute_{random.randint(1, 50)}"
            value = f"value_{''.join(random.choices(string.ascii_letters, k=100))}"
            cursor.execute("""
                INSERT OR IGNORE INTO memory (entity, attribute, value, created_at)
                VALUES (?, ?, ?, ?)
            """, (entity, attribute, value, datetime.now()))
        print("done")
        
        # 4. conversations - 1000 entries
        print("  -> conversations...", end=" ", flush=True)
        for i in range(1000):
            user_msg = f"User message {i}: {''.join(random.choices(string.ascii_letters + ' ', k=200))}"
            asst_msg = f"Assistant response {i}: {''.join(random.choices(string.ascii_letters + ' ', k=500))}"
            cursor.execute("""
                INSERT INTO conversations (session_id, user_message, assistant_message, timestamp)
                VALUES (?, ?, ?, ?)
            """, (f"session_{random.randint(1, 100)}", user_msg, asst_msg, datetime.now() - timedelta(hours=random.randint(1, 1000))))
        print("done")
        
        conn.commit()
    
    # 5. ChromaDB - 1000 semantic memories
    print("  -> ChromaDB semantic memories...", end=" ", flush=True)
    try:
        from services.memory import memory_manager
        for i in range(100): # Reduced to 100 for speed in this run, scale up if needed
            text = f"I remember that user likes {random.choice(['coffee', 'tea', 'hiking', 'coding'])} {i}"
            memory_manager.add_semantic_memory(
                text=text,
                metadata={"type": "benchmark", "index": i}
            )
        print("done (added 100 for speed)")
    except Exception as e:
        print(f"FAILED: {e}")
    
    print("[OK] Dummy data inserted!\n")


def cleanup_dummy_data():
    print("\nCleaning up benchmark data...")
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM user_profile WHERE source = 'benchmark' OR key LIKE 'benchmark_%'")
            cursor.execute("DELETE FROM todos WHERE task LIKE 'Benchmark task%'")
            cursor.execute("DELETE FROM memory WHERE entity LIKE 'benchmark_%'")
            cursor.execute("DELETE FROM conversations WHERE user_message LIKE 'User message %'")
            conn.commit()
        print("[OK] Cleanup complete!")
    except Exception as e:
        print(f"[WARN] Cleanup failed: {e}")


def run_benchmarks():
    print("=" * 60)
    print("PERFORMANCE BENCHMARKS (Resume Metrics)")
    print("=" * 60)
    
    # --- DB BENCHMARKS ---
    
    # Benchmark 1: SQLite user_profile query
    times = []
    for _ in range(100):
        start = time.perf_counter()
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM user_profile")
            rows = cursor.fetchall()
        times.append((time.perf_counter() - start) * 1000)
    
    print(f"\n[SQLite: SELECT * FROM user_profile ({len(rows)} rows)]")
    print(f"  Avg: {statistics.mean(times):.2f}ms")
    # print(f"  P95: {sorted(times)[94]:.2f}ms")
    
    # Benchmark 2: Tool execution
    from tools import get_todos, retrieve_all_profile_facts
    
    times = []
    for _ in range(50):
        start = time.perf_counter()
        todos = get_todos()
        times.append((time.perf_counter() - start) * 1000)
    
    print(f"\n[Tool: get_todos() - {len(todos)} items]")
    print(f"  Avg: {statistics.mean(times):.2f}ms")
    
    # Benchmark 3: Cache performance
    from personalization import get_personality_engine
    from utils.performance import clear_cache
    
    clear_cache()  # Ensure cold start
    engine = get_personality_engine()
    
    start = time.perf_counter()
    profile1 = engine.get_personality_profile()
    first_call = (time.perf_counter() - start) * 1000
    
    start = time.perf_counter()
    profile2 = engine.get_personality_profile()
    second_call = (time.perf_counter() - start) * 1000
    
    print(f"\n[Cache: Personality Profile]")
    print(f"  Cold (miss): {first_call:.2f}ms")
    print(f"  Warm (hit):  {second_call:.3f}ms")
    if second_call > 0:
        print(f"  Speedup:     {first_call/second_call:.0f}x")

    # --- LLM & AI BENCHMARKS ---

    try:
        from services.llm import ask_llm
        print("\n[LLM Inference Latency]")
        prompts = [
            [{"role": "user", "content": "What is 2+2? Answer with just the number."}],
            [{"role": "user", "content": "Say hello world."}],
        ]
        
        times = []
        for prompt in prompts:
            print("  -> Querying LLM...", end=" ", flush=True)
            start = time.perf_counter()
            response = ask_llm(prompt)
            elapsed = (time.perf_counter() - start) * 1000
            times.append(elapsed)
            print(f"{elapsed:.0f}ms")
        
        if times:
            print(f"  Avg Inference: {statistics.mean(times):.0f}ms")
    except Exception as e:
        print(f"  [WARN] LLM Benchmark failed: {e}")

    # --- EMBEDDING BENCHMARKS ---
    try:
        from services.memory import memory_manager
        print("\n[Embedding Throughput - ChromaDB]")
        texts = [f"Performance test memory {i}" for i in range(20)]
        
        print(f"  -> Embedding {len(texts)} texts...", end=" ", flush=True)
        start = time.perf_counter()
        for text in texts:
            memory_manager.add_semantic_memory(text, {"type": "bench_throughput"})
        elapsed = time.perf_counter() - start
        
        throughput = len(texts) / elapsed
        print(f"Done in {elapsed:.2f}s")
        print(f"  Throughput: {throughput:.1f} texts/sec")
        
        # Search Latency
        print("  -> Vector Search Latency...", end=" ", flush=True)
        start = time.perf_counter()
        memory_manager.search_memories("test query", n_results=10)
        elapsed = (time.perf_counter() - start) * 1000
        print(f"{elapsed:.1f}ms")

    except Exception as e:
         print(f"  [WARN] Embedding Benchmark failed: {e}")

    # --- AGENT E2E BENCHMARKS ---
    try:
        from agent import run_agent
        print("\n[Agent End-to-End Latency]")
        
        # Simple task
        query = "What is on my todo list?"
        print(f"  Query: '{query}'")
        
        start = time.perf_counter()
        # Mocking history as empty list
        response, is_chat = run_agent(query, [])
        elapsed = (time.perf_counter() - start) * 1000
        
        print(f"  Total Latency: {elapsed:.0f}ms")
        print(f"  Response Len:  {len(response)} chars")
        
    except Exception as e:
        print(f"  [WARN] Agent Benchmark failed: {e}")

    print("\n" + "=" * 60)


if __name__ == "__main__":
    import sys
    
    if "--cleanup-only" in sys.argv:
        cleanup_dummy_data()
    elif "--no-cleanup" in sys.argv:
        generate_dummy_data()
        run_benchmarks()
        print("\n[WARN] Dummy data NOT cleaned up (--no-cleanup flag)")
    else:
        generate_dummy_data()
        run_benchmarks()
        cleanup_dummy_data()
