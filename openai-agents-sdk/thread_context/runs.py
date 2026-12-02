import threading


class RunStore:
    """In-flight agent runs, keyed by channel and thread, so the stop button can stop them."""

    def __init__(self):
        self._runs: dict[str, dict[threading.Event, str]] = {}
        self._lock = threading.Lock()

    def start(
        self, channel_id: str, thread_ts: str, message_ts: str
    ) -> threading.Event:
        stopped = threading.Event()
        with self._lock:
            self._runs.setdefault(f"{channel_id}:{thread_ts}", {})[stopped] = message_ts
        return stopped

    def finish(self, channel_id: str, thread_ts: str, stopped: threading.Event) -> None:
        key = f"{channel_id}:{thread_ts}"
        with self._lock:
            runs = self._runs.get(key, {})
            runs.pop(stopped, None)
            if not runs:
                self._runs.pop(key, None)

    def stop(self, channel_id: str, thread_ts: str, stopped_ts: str) -> None:
        """Stop the thread's runs for messages from before the stop, so a newer run keeps going."""
        key = f"{channel_id}:{thread_ts}"
        with self._lock:
            runs = self._runs.get(key, {})
            earlier = [
                stopped
                for stopped, message_ts in runs.items()
                if float(message_ts) < float(stopped_ts)
            ]
            for stopped in earlier:
                del runs[stopped]
            if not runs:
                self._runs.pop(key, None)
        for stopped in earlier:
            stopped.set()
