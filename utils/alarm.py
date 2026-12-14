"""Audio alarm using pygame. Fails gracefully on machines without audio output."""
import math
import os
import struct
import wave


def ensure_alarm_file(path: str):
    """Generate a two-tone alarm.wav if it does not exist yet."""
    if os.path.exists(path):
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    rate, frames = 22050, []
    for freq in (880, 660, 880, 660):
        for i in range(int(rate * 0.18)):
            env = min(1.0, i / 400, (int(rate * 0.18) - i) / 400)
            frames.append(int(32767 * 0.6 * env * math.sin(2 * math.pi * freq * i / rate)))
    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(b"".join(struct.pack("<h", s) for s in frames))


class AlarmManager:
    def __init__(self, path: str):
        self.muted = False
        self.playing = False
        self._sound = None
        ensure_alarm_file(path)
        try:
            import pygame
            pygame.mixer.init()
            self._sound = pygame.mixer.Sound(path)
        except Exception as exc:  # no audio device, missing pygame, etc.
            print(f"[alarm] audio disabled: {exc}")

    def start(self):
        if self._sound and not self.playing and not self.muted:
            self._sound.play(loops=-1)
            self.playing = True

    def stop(self):
        if self._sound and self.playing:
            self._sound.stop()
        self.playing = False

    def set_muted(self, muted: bool):
        self.muted = muted
        if muted:
            self.stop()
