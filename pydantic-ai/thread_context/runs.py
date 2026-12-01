import threading

from pydantic_ai import CancellationToken


class RunStore:
    """In-flight agent runs, keyed by channel and thread, so the stop button can cancel them."""

    def __init__(self):
        self._runs: dict[str, set[CancellationToken]] = {}
        self._lock = threading.Lock()

    def start(self, channel_id: str, thread_ts: str) -> CancellationToken:
        token = CancellationToken()
        with self._lock:
            self._runs.setdefault(f"{channel_id}:{thread_ts}", set()).add(token)
        return token

    def finish(self, channel_id: str, thread_ts: str, token: CancellationToken) -> None:
        key = f"{channel_id}:{thread_ts}"
        with self._lock:
            runs = self._runs.get(key, set())
            runs.discard(token)
            if not runs:
                self._runs.pop(key, None)

    def stop(self, channel_id: str, thread_ts: str) -> None:
        """Cancel every run in a thread."""
        with self._lock:
            runs = self._runs.pop(f"{channel_id}:{thread_ts}", set())
        for token in runs:
            token.cancel()
