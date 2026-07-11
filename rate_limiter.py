import asyncio
import time

class AsyncTokenBucket:
    """
    An async Token Bucket rate limiter to throttle API requests.
    e.g., 45 RPM means capacity=45, fill_rate=45/60.0 tokens per second.
    """
    def __init__(self, capacity: int, fill_rate: float):
        self.capacity = capacity
        self.tokens = capacity
        self.fill_rate = fill_rate
        self.last_fill = time.monotonic()
        self._lock = asyncio.Lock()

    async def acquire(self):
        while True:
            async with self._lock:
                now = time.monotonic()
                elapsed = now - self.last_fill
                # Replenish tokens based on elapsed time
                self.tokens = min(self.capacity, self.tokens + elapsed * self.fill_rate)
                self.last_fill = now
                
                if self.tokens >= 1:
                    self.tokens -= 1
                    return
            # If no tokens, yield control and sleep briefly before checking again
            await asyncio.sleep(0.1)

# Global instances for Gemini
# Token Bucket: 45 Requests Per Minute (capacity=45, fill_rate=45/60 tokens/sec)
gemini_rpm_limiter = AsyncTokenBucket(capacity=45, fill_rate=45/60.0)

# Semaphore(50): Caps maximum concurrent in-flight requests to 50 across all leads.
gemini_concurrency_semaphore = asyncio.Semaphore(50)
