from cachetools import LRUCache

# Maxsize=50 prevents OOM by ensuring only up to 50 leads have their FAISS indices in memory.
# When the 51st index is added, the least recently used one is automatically evicted.
faiss_lru_cache = LRUCache(maxsize=50)

def get_index_from_cache(lead_id: str):
    return faiss_lru_cache.get(lead_id)

def set_index_in_cache(lead_id: str, index, text_chunks: list[str]):
    # We store a tuple of (faiss_index, list_of_chunks) because retrieval needs both
    faiss_lru_cache[lead_id] = (index, text_chunks)
