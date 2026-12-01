"""FastAPI backend. Run: uvicorn app.api:app --reload"""
from __future__ import annotations
import os
import tempfile
from fastapi import FastAPI, File, HTTPException, UploadFile
from .agent import Agent, get_llm
from .indexer import Indexer
from .pipeline import process_video
from .synthetic import generate_video
from .telemetry import SCENARIOS
from .vision import get_captioner

app = FastAPI(title="DroneGuard AI")
ix = Indexer(os.getenv("DB_PATH", ":memory:"))
agent = Agent(ix, get_llm())


@app.post("/ingest/sample")
def ingest_sample(scenario: str = "intrusion", reset: bool = True):
    if scenario not in SCENARIOS:
        raise HTTPException(400, f"scenario must be one of {SCENARIOS}")
    if reset:
        ix.reset()
    path = generate_video(os.path.join(tempfile.mkdtemp(), "sample.mp4"), scenario)
    return process_video(path, ix, scenario)


@app.post("/ingest/video")
async def ingest_video(file: UploadFile = File(...), scenario: str = "normal",
                       captioner: str = "mock", reset: bool = True):
    if reset:
        ix.reset()
    path = os.path.join(tempfile.mkdtemp(), file.filename or "upload.mp4")
    with open(path, "wb") as f:
        f.write(await file.read())
    return process_video(path, ix, scenario, get_captioner(captioner))


@app.get("/frames")
def frames(obj: str | None = None, time_from: str | None = None, time_to: str | None = None):
    return ix.search_frames(obj, time_from, time_to)


@app.get("/alerts")
def alerts(min_severity: str | None = None):
    return ix.get_alerts(min_severity)


@app.post("/ask")
def ask(question: str):
    return {"answer": agent.ask(question)}


@app.get("/summary")
def summary():
    return {"summary": agent.summarize()}
