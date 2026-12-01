import threading


class RunStore:
    """In-flight agent runs, keyed by channel and thread, so the stop button can stop them."""

    def __init__(self):
        self._runs: dict[str, set[threading.Event]] = {}
        self._lock = threading.Lock()

    def start(self, channel_id: str, thread_ts: str) -> threading.Event:
        stopped = threading.Event()
        with self._lock:
            self._runs.setdefault(f"{channel_id}:{thread_ts}", set()).add(stopped)
        return stopped

    def finish(self, channel_id: str, thread_ts: str, stopped: threading.Event) -> None:
        key = f"{channel_id}:{thread_ts}"
        with self._lock:
            runs = self._runs.get(key, set())
            runs.discard(stopped)
            if not runs:
                self._runs.pop(key, None)

    def stop(self, channel_id: str, thread_ts: str) -> None:
        """Stop every run in a thread."""
        with self._lock:
            runs = self._runs.pop(f"{channel_id}:{thread_ts}", set())
        for stopped in runs:
            stopped.set()
