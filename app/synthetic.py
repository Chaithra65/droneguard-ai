"""Generates a synthetic sample video (red box = person, blue box = vehicle)."""
from __future__ import annotations
import cv2
import numpy as np


def generate_video(path: str, scenario: str = "normal", seconds: int = 30, fps: int = 5) -> str:
    w, h = 320, 240
    out = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
    for i in range(seconds * fps):
        t = i / fps
        f = np.full((h, w, 3), (60, 120, 60), np.uint8)          # green ground
        cv2.rectangle(f, (0, 100), (w, 140), (90, 90, 90), -1)   # road
        if 5 <= t < 12 or scenario == "night":
            x = int(20 + 20 * t) % 260
            cv2.rectangle(f, (x, 105), (x + 50, 135), (255, 0, 0), -1)  # vehicle (blue)
        if scenario == "intrusion" and 10 <= t < 20:
            cv2.rectangle(f, (150, 160), (175, 210), (0, 0, 255), -1)   # person (red)
        out.write(f)
    out.release()
    return path
