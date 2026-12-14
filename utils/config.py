"""Central configuration. Every tunable threshold lives here so nothing is hard-coded elsewhere."""
import os


class Config:
    # --- Camera ---
    CAMERA_INDEX = int(os.getenv("CAMERA_INDEX", 0))
    FRAME_WIDTH = 960
    FRAME_HEIGHT = 540
    JPEG_QUALITY = 80
    MIRROR = True                     # mirror preview like a selfie camera

    # --- Eye / blink / drowsiness ---
    EAR_THRESHOLD = 0.21              # below this the eye is considered closed
    BLINK_MIN_SEC = 0.05
    BLINK_MAX_SEC = 0.60
    EYES_CLOSED_WARN_SEC = 0.50       # warning level
    DROWSY_ALERT_SEC = 1.50           # critical level -> alarm

    # --- Yawning ---
    MAR_THRESHOLD = 0.60
    YAWN_MIN_SEC = 1.20

    # --- Head pose (degrees) ---
    YAW_LIMIT = 25
    PITCH_LIMIT = 20
    ROLL_LIMIT = 25
    YAW_INVERT = False                # flip if Left/Right look swapped on your camera
    PITCH_INVERT = False              # flip if Up/Down look swapped on your camera
    AWAY_ALERT_SEC = 2.0
    POSTURE_WARN_SEC = 2.5
    NO_FACE_ALERT_SEC = 2.5

    # --- Safety score (points per second unless stated) ---
    SCORE_DROWSY_PENALTY = 6.0
    SCORE_EYES_CLOSED_PENALTY = 2.0
    SCORE_AWAY_PENALTY = 3.0
    SCORE_POSTURE_PENALTY = 1.5
    SCORE_YAWN_PENALTY = 5.0          # one-off per yawn
    SCORE_RECOVERY = 0.8

    # --- Overlay ---
    SHOW_FULL_MESH = True

    # --- Alarm / events ---
    ALARM_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "sounds", "alarm.wav")
    MAX_EVENTS = 200
