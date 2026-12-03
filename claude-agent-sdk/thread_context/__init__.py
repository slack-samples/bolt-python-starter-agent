from .runs import RunStore
from .store import SessionStore

run_store = RunStore()
session_store = SessionStore()

__all__ = ["run_store", "session_store"]
