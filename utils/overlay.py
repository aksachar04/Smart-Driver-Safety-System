"""Draws the AI overlay (mesh, eye/mouth landmarks, head arrow, HUD) on the video frame."""
import cv2
import mediapipe as mp
import numpy as np

from .metrics import LEFT_EYE, RIGHT_EYE, MOUTH_OUTLINE

TESSELATION = list(mp.solutions.face_mesh.FACEMESH_TESSELATION)
LEVEL_COLORS = {0: (120, 220, 90), 1: (40, 200, 250), 2: (70, 70, 245)}  # BGR


class OverlayRenderer:
    def __init__(self, cfg):
        self.cfg = cfg

    def draw(self, frame, metrics, state, level: int, driver_status: str, fps: float):
        h, w = frame.shape[:2]
        color = LEVEL_COLORS[level]
        if metrics is not None:
            pts = metrics.points.astype(int)
            if self.cfg.SHOW_FULL_MESH:
                layer = frame.copy()
                for a, b in TESSELATION:
                    cv2.line(layer, tuple(pts[a]), tuple(pts[b]), (150, 130, 90), 1, cv2.LINE_AA)
                cv2.addWeighted(layer, 0.35, frame, 0.65, 0, frame)
            eye_col = (70, 70, 245) if state.eyes_closed else (230, 200, 60)
            for idx in (LEFT_EYE, RIGHT_EYE):
                cv2.polylines(frame, [pts[idx]], True, eye_col, 2, cv2.LINE_AA)
            mouth_col = (60, 160, 250) if state.yawning else (200, 120, 240)
            cv2.polylines(frame, [pts[MOUTH_OUTLINE]], True, mouth_col, 2, cv2.LINE_AA)
            self._arrow(frame, pts[1], metrics, color)
            x, y, bw, bh = cv2.boundingRect(pts)
            cv2.rectangle(frame, (x, y), (x + bw, y + bh), color, 1, cv2.LINE_AA)
        self._hud(frame, driver_status, fps, color, w, h, metrics)
        if level == 2:   # red frame border while in critical alert
            cv2.rectangle(frame, (0, 0), (w - 1, h - 1), LEVEL_COLORS[2], 6)
        return frame

    @staticmethod
    def _arrow(frame, nose, m, color):
        end = (int(nose[0] + m.yaw * 3.5), int(nose[1] + m.pitch * 3.5))
        cv2.arrowedLine(frame, tuple(nose), end, color, 3, cv2.LINE_AA, tipLength=0.3)

    @staticmethod
    def _hud(frame, status, fps, color, w, h, m):
        cv2.rectangle(frame, (0, 0), (w, 38), (20, 14, 12), -1)
        cv2.putText(frame, f"STATUS: {status.upper()}", (14, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.65, color, 2, cv2.LINE_AA)
        cv2.putText(frame, f"{fps:4.1f} FPS", (w - 110, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (230, 230, 230), 1, cv2.LINE_AA)
        if m is not None:
            txt = f"EAR {m.ear:.2f}  MAR {m.mar:.2f}  YAW {m.yaw:+.0f}  PITCH {m.pitch:+.0f}  ROLL {m.roll:+.0f}"
            cv2.putText(frame, txt, (14, h - 14), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (210, 210, 210), 1, cv2.LINE_AA)
