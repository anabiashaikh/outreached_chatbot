import asyncio
import pytest
import aiosqlite
import httpx
import uuid
from faiss_cache import faiss_lru_cache, get_index_from_cache, set_index_in_cache
from locks import lead_locks
from database import DB_NAME, init_db, seed_dummy_data

@pytest.fixture(autouse=True)
def setup_db():
    import os
    if os.path.exists(DB_NAME):
        os.remove(DB_NAME)
    asyncio.run(init_db())
    asyncio.run(seed_dummy_data())

def test_thundering_herd_lock():
    async def _test():
        lead_id = "test_lead_herd"
        
        # Pre-populate DB so it doesn't fail
        async with aiosqlite.connect(DB_NAME) as db:
            await db.execute("INSERT INTO leads (lead_id, scraped_text) VALUES (?, ?)", (lead_id, "Some text"))
            await db.commit()
        
        from locks import get_lead_lock
        # All should get the exact same lock instance
        tasks = [asyncio.sleep(0, result=get_lead_lock(lead_id)) for _ in range(10)]
        results = await asyncio.gather(*tasks)
        
        first_lock = results[0]
        for r in results[1:]:
            assert r is first_lock
    asyncio.run(_test())

def test_cache_eviction():
    faiss_lru_cache.clear()
    
    for i in range(51):
        set_index_in_cache(f"lead_{i}", f"index_{i}", [f"chunk_{i}"])
        
    assert len(faiss_lru_cache) == 50
    # lead_0 should be evicted as it was least recently used
    assert get_index_from_cache("lead_0") is None
    # lead_50 should be present
    assert get_index_from_cache("lead_50") == ("index_50", ["chunk_50"])

def test_atomic_increment():
    async def _test():
        from database import atomic_increment_count, init_session
        session_id = str(uuid.uuid4())
        lead_id = "lead_123"
        await init_session(session_id, lead_id)
        
        # We do 25 concurrent increments. It should only go up to 20.
        tasks = [atomic_increment_count(session_id) for _ in range(25)]
        results = await asyncio.gather(*tasks)
        
        # Max value in results should be 20
        assert max(results) == 20
        
        # Check DB directly
        async with aiosqlite.connect(DB_NAME) as db:
            async with db.execute("SELECT message_count FROM sessions WHERE session_id = ?", (session_id,)) as cursor:
                row = await cursor.fetchone()
                assert row[0] == 20
    asyncio.run(_test())
