import logging

from vercel.cache.types import AsyncCache
from vercel.functions import AsyncRuntimeCache

logger = logging.getLogger(__name__)


class StopStore:
    """Stop button presses, keyed by channel and thread.

    On Vercel the stop arrives in a different function invocation than the run it
    stops, so runs check this shared cache instead of memory.
    """

    def __init__(self, cache: AsyncCache | None = None, ttl_seconds: int = 3600):
        if cache is None:
            cache = AsyncRuntimeCache(namespace="stops")
        self._cache = cache
        self._ttl_seconds = ttl_seconds

    async def stop(self, channel_id: str, thread_ts: str, stopped_ts: str) -> None:
        await self._cache.set(
            f"{channel_id}:{thread_ts}", stopped_ts, {"ttl": self._ttl_seconds}
        )

    async def is_stopped(
        self, channel_id: str, thread_ts: str, message_ts: str
    ) -> bool:
        """Whether the thread was stopped after the message at `message_ts`, so a later message starts fresh.

        A cache that can't be read, or holds a value that isn't a timestamp, counts as
        not stopped, so the run's own reply or error still posts.
        """
        try:
            stopped_ts = await self._cache.get(f"{channel_id}:{thread_ts}")
            return isinstance(stopped_ts, str) and float(stopped_ts) > float(message_ts)
        except Exception:
            logger.exception("Failed to read the stop marker")
            return False
