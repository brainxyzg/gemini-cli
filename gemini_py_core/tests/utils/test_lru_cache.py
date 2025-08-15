import pytest
from gemini_py_core.utils.lru_cache import LruCache

def test_lru_cache_set_and_get():
    cache = LruCache(max_size=2)
    cache.set("a", 1)
    cache.set("b", 2)

    assert cache.get("a") == 1
    assert cache.get("b") == 2
    assert cache.get("c") is None

def test_lru_cache_eviction():
    cache = LruCache(max_size=2)
    cache.set("a", 1)
    cache.set("b", 2)
    cache.set("c", 3) # This should evict "a"

    assert cache.get("a") is None
    assert cache.get("b") == 2
    assert cache.get("c") == 3

def test_lru_cache_get_updates_recency():
    cache = LruCache(max_size=2)
    cache.set("a", 1)
    cache.set("b", 2)

    # Access "a", making it the most recently used
    cache.get("a")

    # Add a new item, which should evict "b" (the least recently used)
    cache.set("c", 3)

    assert cache.get("b") is None
    assert cache.get("a") == 1
    assert cache.get("c") == 3

def test_lru_cache_clear():
    cache = LruCache(max_size=2)
    cache.set("a", 1)
    cache.set("b", 2)
    cache.clear()

    assert cache.get("a") is None
    assert cache.get("b") is None
    assert len(cache.cache) == 0
