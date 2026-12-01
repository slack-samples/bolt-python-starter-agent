import asyncio


class RunStore:
    """In-flight agent runs, keyed by channel and thread, so the stop button can stop them."""

    def __init__(self):
        self._runs: dict[str, set[asyncio.Event]] = {}

    def start(self, channel_id: str, thread_ts: str) -> asyncio.Event:
        stopped = asyncio.Event()
        self._runs.setdefault(f"{channel_id}:{thread_ts}", set()).add(stopped)
        return stopped

    def finish(self, channel_id: str, thread_ts: str, stopped: asyncio.Event) -> None:
        key = f"{channel_id}:{thread_ts}"
        runs = self._runs.get(key, set())
        runs.discard(stopped)
        if not runs:
            self._runs.pop(key, None)

    def stop(self, channel_id: str, thread_ts: str) -> None:
        """Stop every run in a thread."""
        for stopped in self._runs.pop(f"{channel_id}:{thread_ts}", set()):
            stopped.set()
