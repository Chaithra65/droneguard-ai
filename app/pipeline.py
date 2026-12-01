"""Ties video frames + telemetry + captioner + rules + index together."""
from __future__ import annotations
import cv2
from .indexer import Indexer
from .rules import RuleEngine, max_severity
from .telemetry import TelemetrySimulator
from .vision import Captioner, MockCaptioner


def process_video(video_path: str, indexer: Indexer, scenario: str = "normal",
                  captioner: Captioner | None = None, sample_fps: float = 1.0) -> dict:
    captioner = captioner or MockCaptioner()
    sim, engine = TelemetrySimulator(scenario), RuleEngine()
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise FileNotFoundError(f"Cannot open video: {video_path}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    step = max(1, round(fps / sample_fps))
    idx = n_frames = n_alerts = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if idx % step == 0:
            t = sim.at(idx / fps)
            caption, objects = captioner.describe(frame)
            alerts = engine.evaluate(t, objects)
            indexer.add_frame(t, idx, caption, objects, max_severity(alerts), alerts)
            n_frames += 1
            n_alerts += len(alerts)
        idx += 1
    cap.release()
    return {"frames_indexed": n_frames, "alerts": n_alerts, "scenario": scenario}
