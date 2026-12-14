"""Turns per-frame metrics into time-aware behaviours (closed eyes, yawn, looking away ...)."""
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from .metrics import FaceMetrics


@dataclass
class BehaviorState:
    face: bool = False
    eyes_closed: bool = False
    drowsy: bool = False
    yawning: bool = False
    yawn_started: bool = False
    looking_away: bool = False
    unsafe_posture: bool = False
    head_dir: str = "--"
    # (message, level) pairs produced on the rising edge of a behaviour
    events: List[Tuple[str, str]] = field(default_factory=list)


class BehaviorTracker:
    def __init__(self, cfg):
        self.cfg = cfg
        self.reset()

    def reset(self):
        self.blinks = 0
        self.yawns = 0
        self._t = {}            # timer name -> start time
        self._active = set()    # behaviours currently active (for edge detection)
        self._yawn_counted = False

    # ---- helpers ----
    def _timer(self, name: str, active: bool, now: float) -> float:
        if not active:
            self._t.pop(name, None)
            return 0.0
        self._t.setdefault(name, now)
        return now - self._t[name]

    def _edge(self, name: str, on: bool, st: BehaviorState, msg: str, level: str):
        if on and name not in self._active:
            self._active.add(name)
            st.events.append((msg, level))
        elif not on:
            self._active.discard(name)

    def _direction(self, m: FaceMetrics) -> str:
        c = self.cfg
        if m.yaw > c.YAW_LIMIT:
            return "Right"
        if m.yaw < -c.YAW_LIMIT:
            return "Left"
        if m.pitch > c.PITCH_LIMIT:
            return "Down"
        if m.pitch < -c.PITCH_LIMIT:
            return "Up"
        return "Center"

    # ---- main update ----
    def update(self, m: Optional[FaceMetrics], now: float) -> BehaviorState:
        c, st = self.cfg, BehaviorState()

        no_face_for = self._timer("noface", m is None, now)
        if m is None:
            st.looking_away = no_face_for >= c.NO_FACE_ALERT_SEC
            st.head_dir = "No face"
            self._edge("away", st.looking_away, st, "Driver Not Visible", "critical")
            return st
        st.face = True

        # Eyes / blinks / drowsiness
        closed = m.ear < c.EAR_THRESHOLD
        started = self._t.get("closed")
        closed_for = self._timer("closed", closed, now)
        if not closed and started is not None and c.BLINK_MIN_SEC <= now - started <= c.BLINK_MAX_SEC:
            self.blinks += 1
        st.eyes_closed = closed_for >= c.EYES_CLOSED_WARN_SEC
        st.drowsy = closed_for >= c.DROWSY_ALERT_SEC
        self._edge("eyes", st.eyes_closed, st, "Eyes Closed", "warning")
        self._edge("drowsy", st.drowsy, st, "Drowsiness Detected", "critical")

        # Yawning (counted once per yawn)
        yawn_for = self._timer("yawn", m.mar > c.MAR_THRESHOLD, now)
        st.yawning = yawn_for >= c.YAWN_MIN_SEC
        if st.yawning and not self._yawn_counted:
            self._yawn_counted, self.yawns, st.yawn_started = True, self.yawns + 1, True
            st.events.append(("Yawning", "warning"))
        if m.mar <= c.MAR_THRESHOLD:
            self._yawn_counted = False

        # Head direction / distraction / posture
        st.head_dir = self._direction(m)
        away = abs(m.yaw) > c.YAW_LIMIT
        away_for = self._timer("away", away, now)
        st.looking_away = away_for >= c.AWAY_ALERT_SEC
        self._edge("away", st.looking_away, st, f"Looking {st.head_dir}", "critical")

        bad_posture = abs(m.roll) > c.ROLL_LIMIT or m.pitch > c.PITCH_LIMIT
        posture_for = self._timer("posture", bad_posture, now)
        st.unsafe_posture = posture_for >= c.POSTURE_WARN_SEC
        self._edge("posture", st.unsafe_posture, st, "Unsafe Posture", "warning")
        return st
