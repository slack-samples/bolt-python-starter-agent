import threading

from pydantic_ai import CancellationToken


class RunStore:
    """In-flight agent runs, keyed by channel and thread, so the stop button can cancel them."""

    def __init__(self):
        self._runs: dict[str, dict[CancellationToken, str]] = {}
        self._lock = threading.Lock()

    def start(
        self, channel_id: str, thread_ts: str, message_ts: str
    ) -> CancellationToken:
        token = CancellationToken()
        with self._lock:
            self._runs.setdefault(f"{channel_id}:{thread_ts}", {})[token] = message_ts
        return token

    def finish(self, channel_id: str, thread_ts: str, token: CancellationToken) -> None:
        key = f"{channel_id}:{thread_ts}"
        with self._lock:
            runs = self._runs.get(key, {})
            runs.pop(token, None)
            if not runs:
                self._runs.pop(key, None)

    def stop(self, channel_id: str, thread_ts: str, stopped_ts: str) -> None:
        """Cancel the thread's runs for messages from before the stop, so a newer run keeps going."""
        key = f"{channel_id}:{thread_ts}"
        with self._lock:
            runs = self._runs.get(key, {})
            earlier = [
                token
                for token, message_ts in runs.items()
                if float(message_ts) < float(stopped_ts)
            ]
            for token in earlier:
                del runs[token]
            if not runs:
                self._runs.pop(key, None)
        for token in earlier:
            token.cancel()
