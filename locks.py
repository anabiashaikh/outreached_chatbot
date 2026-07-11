import asyncio
from collections import defaultdict

# A defaultdict to lazily instantiate asyncio locks for each lead_id.
# Since asyncio is single-threaded and dictionary operations in Python (due to GIL) 
# and synchronous defaultdict instantiation are thread-safe/race-free in an asyncio context,
# this guarantees that concurrent requests for the SAME lead_id will share the same lock,
# preventing thundering herds on first hit.
# It is scoped per lead_id, avoiding a single global lock that would serialize everything.
lead_locks: dict[str, asyncio.Lock] = defaultdict(asyncio.Lock)

def get_lead_lock(lead_id: str) -> asyncio.Lock:
    return lead_locks[lead_id]
