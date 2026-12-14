"""Pure geometry helpers: EAR, MAR and head-pose estimation. No state, easy to unit-test."""
from dataclasses import dataclass
from typing import Optional

import cv2
import numpy as np

# MediaPipe Face Mesh landmark indices
LEFT_EYE = [362, 385, 387, 263, 373, 380]
RIGHT_EYE = [33, 160, 158, 133, 153, 144]
MOUTH_VERTICAL = [(81, 178), (13, 14), (311, 402)]
MOUTH_HORIZONTAL = (78, 308)
MOUTH_OUTLINE = [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 308, 415, 310, 311, 312, 13, 82, 81, 80, 191, 78]
POSE_POINTS = [1, 152, 263, 33, 291, 61]   # nose, chin, eye corners, mouth corners

# Generic 3D face model (image convention: +y down, +z away from camera)
MODEL_3D = np.array([
    (0.0, 0.0, 0.0),        # nose tip
    (0.0, 330.0, 65.0),     # chin
    (225.0, -170.0, 135.0),  # subject-left eye outer corner (image right)
    (-225.0, -170.0, 135.0),  # subject-right eye outer corner (image left)
    (150.0, 150.0, 125.0),  # mouth corner (image right)
    (-150.0, 150.0, 125.0),  # mouth corner (image left)
], dtype=np.float64)


@dataclass
class FaceMetrics:
    points: np.ndarray        # (N, 2) pixel coordinates
    ear: float
    mar: float
    yaw: float
    pitch: float
    roll: float


def _dist(a, b) -> float:
    return float(np.linalg.norm(a - b))


def eye_aspect_ratio(pts: np.ndarray, idx) -> float:
    p = [pts[i] for i in idx]
    return (_dist(p[1], p[5]) + _dist(p[2], p[4])) / (2.0 * _dist(p[0], p[3]) + 1e-6)


def mouth_aspect_ratio(pts: np.ndarray) -> float:
    vertical = np.mean([_dist(pts[a], pts[b]) for a, b in MOUTH_VERTICAL])
    return float(vertical / (_dist(pts[MOUTH_HORIZONTAL[0]], pts[MOUTH_HORIZONTAL[1]]) + 1e-6))


def head_pose(pts: np.ndarray, w: int, h: int, yaw_invert=False, pitch_invert=False):
    """Return (yaw, pitch, roll) in degrees using solvePnP against a generic 3D face model."""
    image_pts = np.array([pts[i] for i in POSE_POINTS], dtype=np.float64)
    cam = np.array([[w, 0, w / 2], [0, w, h / 2], [0, 0, 1]], dtype=np.float64)
    ok, rvec, _ = cv2.solvePnP(MODEL_3D, image_pts, cam, np.zeros((4, 1)), flags=cv2.SOLVEPNP_ITERATIVE)
    if not ok:
        return 0.0, 0.0, 0.0
    angles, *_ = cv2.RQDecomp3x3(cv2.Rodrigues(rvec)[0])
    pitch, yaw = angles[0], angles[1]
    pitch = pitch - 180 if pitch > 90 else pitch + 180 if pitch < -90 else pitch   # wrap-around fix
    # Roll from the eye line is more stable than the PnP value
    dx, dy = pts[263] - pts[33]
    roll = float(np.degrees(np.arctan2(dy, dx)))
    return (-yaw if yaw_invert else yaw), (-pitch if pitch_invert else pitch), roll


def compute_metrics(pts: np.ndarray, w: int, h: int, cfg) -> FaceMetrics:
    ear = (eye_aspect_ratio(pts, LEFT_EYE) + eye_aspect_ratio(pts, RIGHT_EYE)) / 2.0
    yaw, pitch, roll = head_pose(pts, w, h, cfg.YAW_INVERT, cfg.PITCH_INVERT)
    return FaceMetrics(pts, ear, mouth_aspect_ratio(pts), yaw, pitch, roll)
