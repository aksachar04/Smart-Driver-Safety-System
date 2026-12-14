"""Driver safety score (100 -> 0) and the alert level derived from behaviour state."""
from .behavior import BehaviorState


class SafetyScore:
    def __init__(self, cfg):
        self.cfg = cfg
        self.reset()

    def reset(self):
        self.value = 100.0
        self._weighted_sum = 0.0
        self._elapsed = 0.0

    def update(self, dt: float, st: BehaviorState):
        c = self.cfg
        rate = 0.0
        if st.drowsy:
            rate += c.SCORE_DROWSY_PENALTY
        elif st.eyes_closed:
            rate += c.SCORE_EYES_CLOSED_PENALTY
        rate += c.SCORE_AWAY_PENALTY * st.looking_away + c.SCORE_POSTURE_PENALTY * st.unsafe_posture
        if rate:
            self.value -= rate * dt
        elif not st.yawning:
            self.value += c.SCORE_RECOVERY * dt
        if st.yawn_started:
            self.value -= c.SCORE_YAWN_PENALTY
        self.value = max(0.0, min(100.0, self.value))
        self._weighted_sum += self.value * dt
        self._elapsed += dt

    @property
    def average(self) -> float:
        return self._weighted_sum / self._elapsed if self._elapsed else 100.0

    @staticmethod
    def band(v: float) -> str:
        return "green" if v >= 90 else "yellow" if v >= 70 else "red"


def alert_level(st: BehaviorState):
    """Return (level 0-2, message, driver_status)."""
    if not st.face and not st.looking_away:
        return 0, "", "Searching"
    if st.drowsy:
        return 2, "DROWSINESS DETECTED - WAKE UP!", "Drowsy"
    if st.looking_away:
        msg = "DRIVER NOT VISIBLE" if not st.face else "DRIVER LOOKING AWAY - EYES ON ROAD!"
        return 2, msg, "No Driver" if not st.face else "Distracted"
    if st.unsafe_posture:
        return 1, "Unsafe posture - sit upright", "Unsafe Posture"
    if st.yawning:
        return 1, "Fatigue signs - consider a break", "Fatigued"
    if st.eyes_closed:
        return 1, "Eyes closing - stay alert", "Eyes Closing"
    return 0, "", "Attentive"
