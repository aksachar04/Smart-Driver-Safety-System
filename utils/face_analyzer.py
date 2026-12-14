"""MediaPipe Face Mesh wrapper that returns FaceMetrics for the first detected face."""
from typing import Optional

import cv2
import mediapipe as mp
import numpy as np

from .metrics import FaceMetrics, compute_metrics


class FaceAnalyzer:
    def __init__(self, cfg):
        self.cfg = cfg
        self._mesh = mp.solutions.face_mesh.FaceMesh(
            max_num_faces=1, refine_landmarks=True,
            min_detection_confidence=0.5, min_tracking_confidence=0.5)

    def analyze(self, frame_bgr: np.ndarray) -> Optional[FaceMetrics]:
        h, w = frame_bgr.shape[:2]
        result = self._mesh.process(cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB))
        if not result.multi_face_landmarks:
            return None
        lm = result.multi_face_landmarks[0].landmark
        pts = np.array([(p.x * w, p.y * h) for p in lm], dtype=np.float64)
        return compute_metrics(pts, w, h, self.cfg)

    def close(self):
        self._mesh.close()
