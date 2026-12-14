# models/

MediaPipe ships its face-mesh weights inside the pip package, so nothing is required here today.
Drop future custom models (seatbelt, phone, smoking, helmet) in this folder and load them from a
`DetectorPlugin` (see `utils/plugins.py`).
