from collections import OrderedDict
from typing import TypeVar, Generic

K = TypeVar('K')
V = TypeVar('V')

class LruCache(Generic[K, V]):
    def __init__(self, max_size: int):
        if max_size <= 0:
            raise ValueError("LRU Cache size must be positive")
        self.max_size = max_size
        self.cache: OrderedDict[K, V] = OrderedDict()

    def get(self, key: K) -> V | None:
        if key not in self.cache:
            return None

        # Move the accessed item to the end to mark it as recently used.
        self.cache.move_to_end(key)
        return self.cache[key]

    def set(self, key: K, value: V):
        if key in self.cache:
            # Move the existing key to the end.
            self.cache.move_to_end(key)
        self.cache[key] = value

        # If the cache is over capacity, remove the least recently used item.
        if len(self.cache) > self.max_size:
            self.cache.popitem(last=False)

    def clear(self):
        self.cache.clear()
