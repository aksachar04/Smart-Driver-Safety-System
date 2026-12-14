# AI-Based Smart Driver Safety and Fatigue Monitoring System

A real-time driver monitoring dashboard. A webcam watches the driver's face; MediaPipe Face Mesh
extracts 468 landmarks; the system detects drowsiness, yawning, distraction and unsafe posture,
scores the driver from 100 to 0, sounds an alarm and logs every event.

> Final-year CSE (AI & ML) project. Python 3.11+, Flask, OpenCV, MediaPipe, Pygame, Bootstrap 5.

![Dashboard](static/screenshots/dashboard.png)
*(Screenshot placeholder - run the app and save a capture as `static/screenshots/dashboard.png`.)*

## Features
- Live webcam stream with AI overlay: face mesh, eye and mouth landmarks, head-direction arrow, status text, FPS
- Drowsiness (eyes closed), yawning, looking-away, unsafe-posture and no-driver detection
- Head-pose estimation (yaw / pitch / roll) via `solvePnP`
- Safety score with animated circular gauge: 100-90 green, 89-70 yellow, 69-0 red
- Audio alarm (Pygame), red warning banner and dashboard animation on critical alerts
- Event log (newest first), blink and yawn counters, warnings, alerts, session timer, average score
- Plugin-ready architecture for future detectors

## Requirements
- Python 3.11 or 3.12 (MediaPipe 0.10.14 has no wheels for 3.13 yet)
- A webcam, and speakers for the alarm
- Packages in `requirements.txt`

## Installation
```bash
cd DriverSafetySystem
python -m venv venv
venv\Scripts\activate          # Windows   (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
python app.py
```
Open **http://127.0.0.1:5000**. To use another camera: `CAMERA_INDEX=1 python app.py`
(Windows PowerShell: `$env:CAMERA_INDEX=1; python app.py`).

## How it works
1. `DriverMonitor` (background thread) reads a frame and mirrors it.
2. `FaceAnalyzer` runs MediaPipe Face Mesh and returns pixel landmarks.
3. `metrics.py` computes:
   - **EAR** (eye aspect ratio): `(|p2-p6| + |p3-p5|) / (2|p1-p4|)`, eye closed when below 0.21
   - **MAR** (mouth aspect ratio): mouth opening / mouth width, yawn when above 0.60 for 1.2 s
   - **Head pose**: `solvePnP` on six landmarks against a generic 3D face model
4. `BehaviorTracker` turns per-frame values into time-based behaviours (eyes closed 1.5 s = drowsy,
   looking away 2 s = distracted) and emits one event per occurrence.
5. `SafetyScore` applies penalties per second and recovers while the driver is attentive.
6. `AlarmManager` plays the alarm while the alert level is Critical.
7. `OverlayRenderer` draws the HUD, and Flask serves the video (MJPEG) plus `/api/state` JSON, which `app.js` polls every 400 ms.

## Architecture
```
DriverSafetySystem/
├── app.py                 Flask routes only
├── utils/
│   ├── config.py          all thresholds in one place
│   ├── metrics.py         EAR, MAR, head pose (pure functions)
│   ├── face_analyzer.py   MediaPipe wrapper
│   ├── behavior.py        time-aware behaviour state machine
│   ├── safety.py          score + alert level
│   ├── alarm.py           Pygame alarm (generates alarm.wav if missing)
│   ├── events.py          thread-safe event log
│   ├── overlay.py         OpenCV drawing
│   ├── monitor.py         pipeline orchestrator (thread)
│   └── plugins.py         DetectorPlugin interface + roadmap stubs
├── templates/index.html   dashboard
├── static/{css,js,icons,sounds,screenshots}
└── models/                future custom models
```

## Calibration
Everything is tunable in `utils/config.py`. The status bar at the bottom of the video shows live
EAR / MAR / yaw / pitch / roll. If **Left/Right** or **Up/Down** look reversed on your camera set
`YAW_INVERT` / `PITCH_INVERT`. If glasses or a narrow-eyed face trigger false drowsiness, lower `EAR_THRESHOLD` (e.g. 0.18).

## Adding a new detector
```python
from utils.plugins import DetectorPlugin
class PhoneDetector(DetectorPlugin):
    name = "phone"
    def process(self, frame, ctx):
        return {"detected": False}
# in app.py
monitor.register_plugin(PhoneDetector())
```
Results appear under `plugins` in `/api/state`.

## Future scope
Seatbelt, phone, smoking and helmet detection (YOLO models in `models/`), GPS speed-aware alerts,
cloud database and per-driver history (`CloudRepository`), fleet dashboard, night/IR camera support, SMS/email alerts.

## Limitations
This is an academic prototype, not a certified safety device. Accuracy depends on lighting, camera
angle and glasses; do not rely on it as the only safeguard while driving.
