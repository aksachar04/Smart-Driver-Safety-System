"""Plugin interface so new detectors can be added without touching the core pipeline.

Example:
    class PhoneDetector(DetectorPlugin):
        name = "phone"
        def process(self, frame, ctx):
            return {"detected": False}
    monitor.register_plugin(PhoneDetector())
"""
from abc import ABC, abstractmethod


class DetectorPlugin(ABC):
    name = "plugin"

    @abstractmethod
    def process(self, frame, ctx: dict) -> dict:
        """Inspect the frame (BGR) and return a JSON-serialisable dict. ctx has face metrics/state."""


# --- Roadmap stubs (not registered by default) ---
class SeatbeltDetector(DetectorPlugin):
    name = "seatbelt"
    def process(self, frame, ctx): raise NotImplementedError

class PhoneDetector(DetectorPlugin):
    name = "phone"
    def process(self, frame, ctx): raise NotImplementedError

class SmokingDetector(DetectorPlugin):
    name = "smoking"
    def process(self, frame, ctx): raise NotImplementedError

class HelmetDetector(DetectorPlugin):
    name = "helmet"
    def process(self, frame, ctx): raise NotImplementedError


class GPSProvider:
    """Future: return speed/location so alerts can be speed-aware."""
    def read(self): raise NotImplementedError


class CloudRepository:
    """Future: persist sessions/events to a cloud database for driver history."""
    def save_session(self, summary: dict): raise NotImplementedError
