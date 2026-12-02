import asyncio


class RunStore:
    """In-flight agent runs, keyed by channel and thread, so the stop button can stop them."""

    def __init__(self):
        self._runs: dict[str, dict[asyncio.Event, str]] = {}

    def start(self, channel_id: str, thread_ts: str, message_ts: str) -> asyncio.Event:
        stopped = asyncio.Event()
        self._runs.setdefault(f"{channel_id}:{thread_ts}", {})[stopped] = message_ts
        return stopped

    def finish(self, channel_id: str, thread_ts: str, stopped: asyncio.Event) -> None:
        key = f"{channel_id}:{thread_ts}"
        runs = self._runs.get(key, {})
        runs.pop(stopped, None)
        if not runs:
            self._runs.pop(key, None)

    def stop(self, channel_id: str, thread_ts: str, stopped_ts: str) -> None:
        """Stop the thread's runs for messages from before the stop, so a newer run keeps going."""
        key = f"{channel_id}:{thread_ts}"
        runs = self._runs.get(key, {})
        for stopped, message_ts in list(runs.items()):
            if float(message_ts) < float(stopped_ts):
                stopped.set()
                del runs[stopped]
        if not runs:
            self._runs.pop(key, None)
