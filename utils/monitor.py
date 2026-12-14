"""DriverMonitor: background thread that owns the camera and runs the full AI pipeline."""
import threading
import time

import cv2
import numpy as np

from .alarm import AlarmManager
from .behavior import BehaviorTracker
from .config import Config
from .events import EventLogger
from .face_analyzer import FaceAnalyzer
from .overlay import OverlayRenderer
from .safety import SafetyScore, alert_level


class DriverMonitor:
    def __init__(self, cfg: Config = Config):
        self.cfg = cfg
        self.analyzer = FaceAnalyzer(cfg)
        self.tracker = BehaviorTracker(cfg)
        self.score = SafetyScore(cfg)
        self.events = EventLogger(cfg.MAX_EVENTS)
        self.alarm = AlarmManager(cfg.ALARM_FILE)
        self.overlay = OverlayRenderer(cfg)
        self.plugins = []

        self._lock = threading.Lock()
        self._frame_ready = threading.Condition(self._lock)
        self._jpeg = self._placeholder("Starting camera...")
        self._state = {}
        self._running = False
        self._thread = None
        self._reset_session()

    # ---------- lifecycle ----------
    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False
        self.alarm.stop()

    def register_plugin(self, plugin):
        self.plugins.append(plugin)

    def reset_session(self):
        self._reset_session()
        self.events.clear()
        self.events.add("Session reset", "info")

    def _reset_session(self):
        self.tracker.reset()
        self.score.reset()
        self._session_start = time.time()
        self._warnings = self._alerts = 0
        self._prev_level = 0
        self._fps = 0.0
        self._proc_ms = 0.0

    # ---------- public accessors ----------
    def get_state(self) -> dict:
        with self._lock:
            state = dict(self._state)
        state["events"] = self.events.recent()
        return state

    def stream(self):
        """Generator for the MJPEG endpoint."""
        while True:
            with self._frame_ready:
                self._frame_ready.wait(timeout=1.0)
                jpeg = self._jpeg
            yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + jpeg + b"\r\n"

    # ---------- internals ----------
    def _placeholder(self, text: str) -> bytes:
        img = np.full((self.cfg.FRAME_HEIGHT, self.cfg.FRAME_WIDTH, 3), (22, 17, 13), np.uint8)
        cv2.putText(img, text, (40, self.cfg.FRAME_HEIGHT // 2), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (200, 200, 200), 2, cv2.LINE_AA)
        return cv2.imencode(".jpg", img)[1].tobytes()

    def _open_camera(self):
        cap = cv2.VideoCapture(self.cfg.CAMERA_INDEX)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.cfg.FRAME_WIDTH)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.cfg.FRAME_HEIGHT)
        return cap if cap.isOpened() else None

    def _publish(self, jpeg: bytes, state: dict):
        with self._frame_ready:
            self._jpeg, self._state = jpeg, state
            self._frame_ready.notify_all()

    def _loop(self):
        cap = None
        last = time.time()
        while self._running:
            if cap is None:
                cap = self._open_camera()
                if cap is None:
                    self._publish(self._placeholder("Camera unavailable - check connection"),
                                  self._build_state(None, None, 0, "", "No Camera", cam_ok=False))
                    time.sleep(2)
                    continue
                self.events.add("Camera connected", "info")
            ok, frame = cap.read()
            if not ok:
                cap.release()
                cap = None
                self.events.add("Camera disconnected", "warning")
                continue

            t0 = time.time()
            if self.cfg.MIRROR:
                frame = cv2.flip(frame, 1)
            metrics = self.analyzer.analyze(frame)
            st = self.tracker.update(metrics, t0)
            self.score.update(t0 - last, st)
            level, message, status = alert_level(st)
            self._handle_events(st, level)

            ctx = {"metrics": metrics, "state": st}
            plugin_out = {}
            for p in self.plugins:
                try:
                    plugin_out[p.name] = p.process(frame, ctx)
                except Exception as exc:
                    plugin_out[p.name] = {"error": str(exc)}

            dt = time.time() - last
            self._fps = 0.9 * self._fps + 0.1 * (1.0 / dt) if self._fps else 1.0 / max(dt, 1e-3)
            last = time.time()

            frame = self.overlay.draw(frame, metrics, st, level, status, self._fps)
            jpeg = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, self.cfg.JPEG_QUALITY])[1].tobytes()
            self._proc_ms = (time.time() - t0) * 1000
            self._publish(jpeg, self._build_state(metrics, st, level, message, status, plugins=plugin_out))
        if cap:
            cap.release()

    def _handle_events(self, st, level):
        for msg, lvl in st.events:
            self.events.add(msg, lvl)
        if level >= 1 and self._prev_level == 0:
            self._warnings += 1
        if level == 2 and self._prev_level < 2:
            self._alerts += 1
            self.events.add("Alarm Triggered", "critical")
            self.alarm.start()
        elif level < 2 and self._prev_level == 2:
            self.alarm.stop()
            self.events.add("Driver Recovered", "info")
        self._prev_level = level

    def _build_state(self, m, st, level, message, status, cam_ok=True, plugins=None) -> dict:
        score = round(self.score.value)
        return {
            "camera": {"ok": cam_ok, "label": "Online" if cam_ok else "Offline"},
            "ai": "Running" if cam_ok else "Idle",
            "face": bool(st and st.face),
            "eyes": "--" if not (st and st.face) else "Closed" if st.eyes_closed else "Open",
            "mouth": "--" if not (st and st.face) else "Yawning" if st.yawning else "Closed",
            "head": st.head_dir if st else "--",
            "ear": round(m.ear, 2) if m else 0, "mar": round(m.mar, 2) if m else 0,
            "yaw": round(m.yaw) if m else 0, "pitch": round(m.pitch) if m else 0,
            "score": score, "score_band": SafetyScore.band(score),
            "avg_score": round(self.score.average),
            "driver_status": status,
            "alert_level": level, "alert_label": ["Normal", "Warning", "Critical"][level],
            "alert_message": message,
            "alarm_active": self.alarm.playing, "muted": self.alarm.muted,
            "fps": round(self._fps, 1), "latency_ms": round(self._proc_ms),
            "blinks": self.tracker.blinks, "yawns": self.tracker.yawns,
            "warnings": self._warnings, "alerts": self._alerts,
            "session_seconds": int(time.time() - self._session_start),
            "plugins": plugins or {},
        }
