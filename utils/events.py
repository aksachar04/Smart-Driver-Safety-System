"""Thread-safe event log (newest first)."""
import threading
import time
from collections import deque


class EventLogger:
    def __init__(self, maxlen: int = 200):
        self._events = deque(maxlen=maxlen)
        self._lock = threading.Lock()

    def add(self, message: str, level: str = "info"):
        with self._lock:
            self._events.appendleft({"time": time.strftime("%H:%M:%S"), "message": message, "level": level})

    def recent(self, n: int = 30):
        with self._lock:
            return list(self._events)[:n]

    def clear(self):
        with self._lock:
            self._events.clear()
