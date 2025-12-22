"""
Performance optimization utilities.
Includes caching, query optimization, and profiling helpers.
"""

import functools
import time
from typing import Callable, Any
from datetime import datetime, timedelta

from utils.logger import get_logger

logger = get_logger(__name__)


# Simple in-memory cache with TTL
_cache = {}
_cache_timestamps = {}


def cache(ttl_seconds: int = 300):
    """
    Decorator to cache function results with time-to-live.
    
    Args:
        ttl_seconds: Time-to-live in seconds (default: 5 minutes)
    
    Usage:
        @cache(ttl_seconds=60)
        def expensive_function(param):
            # ... expensive operation
            return result
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # Create cache key from function name and arguments
            cache_key = f"{func.__name__}:{str(args)}:{str(kwargs)}"
            
            # Check if cached and not expired
            if cache_key in _cache:
                timestamp = _cache_timestamps.get(cache_key)
                if timestamp and (datetime.now() - timestamp).total_seconds() < ttl_seconds:
                    logger.debug(f"Cache hit: {func.__name__}")
                    return _cache[cache_key]
            
            # Execute function and cache result
            logger.debug(f"Cache miss: {func.__name__}")
            result = func(*args, **kwargs)
            _cache[cache_key] = result
            _cache_timestamps[cache_key] = datetime.now()
            
            return result
        
        return wrapper
    return decorator


def clear_cache():
    """Clear all cached data."""
    global _cache, _cache_timestamps
    _cache.clear()
    _cache_timestamps.clear()
    logger.info("Cache cleared")


def get_cache_stats() -> dict:
    """Get cache statistics."""
    total_entries = len(_cache)
    expired_count = 0
    
    now = datetime.now()
    for key, timestamp in _cache_timestamps.items():
        if (now - timestamp).total_seconds() > 300:  # Default TTL
            expired_count += 1
    
    return {
        "total_entries": total_entries,
        "expired_entries": expired_count,
        "active_entries": total_entries - expired_count
    }


def cleanup_expired_cache():
    """Remove expired entries from cache."""
    global _cache, _cache_timestamps
    
    now = datetime.now()
    expired_keys = []
    
    for key, timestamp in _cache_timestamps.items():
        if (now - timestamp).total_seconds() > 300:
            expired_keys.append(key)
    
    for key in expired_keys:
        del _cache[key]
        del _cache_timestamps[key]
    
    if expired_keys:
        logger.info(f"Cleaned up {len(expired_keys)} expired cache entries")


def profile(func: Callable) -> Callable:
    """
    Decorator to profile function execution time.
    
    Usage:
        @profile
        def my_function():
            # ... code
            pass
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        result = func(*args, **kwargs)
        end_time = time.time()
        
        execution_time = end_time - start_time
        logger.info(f"{func.__name__} executed in {execution_time:.4f}s")
        
        return result
    
    return wrapper


class Timer:
    """
    Context manager for timing code blocks.
    
    Usage:
        with Timer("My operation"):
            # ... code to time
            pass
    """
    
    def __init__(self, name: str = "Operation"):
        self.name = name
        self.start_time = None
    
    def __enter__(self):
        self.start_time = time.time()
        return self
    
    def __exit__(self, *args):
        end_time = time.time()
        elapsed = end_time - self.start_time
        logger.info(f"{self.name} took {elapsed:.4f}s")


def batch_database_operations(operations: list, batch_size: int = 100):
    """
    Execute database operations in batches for better performance.
    
    Args:
        operations: List of operations to execute
        batch_size: Number of operations per batch
    
    Returns:
        List of results
    """
    results = []
    
    for i in range(0, len(operations), batch_size):
        batch = operations[i:i + batch_size]
        logger.debug(f"Executing batch {i//batch_size + 1} ({len(batch)} operations)")
        
        for operation in batch:
            try:
                result = operation()
                results.append(result)
            except Exception as e:
                logger.error(f"Batch operation failed: {e}")
                results.append(None)
    
    return results


def memoize(func: Callable) -> Callable:
    """
    Simple memoization decorator for functions with hashable arguments.
    Caches forever (no TTL). Use for truly static data.
    
    Usage:
        @memoize
        def fibonacci(n):
            if n < 2:
                return n
            return fibonacci(n-1) + fibonacci(n-2)
    """
    cache = {}
    
    @functools.wraps(func)
    def wrapper(*args):
        if args in cache:
            return cache[args]
        result = func(*args)
        cache[args] = result
        return result
    
    return wrapper
