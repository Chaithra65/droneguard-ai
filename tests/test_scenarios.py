"""End-to-end QA: normal and suspicious scenarios through the full pipeline."""
import pytest
from app.agent import Agent
from app.indexer import Indexer
from app.pipeline import process_video
from app.synthetic import generate_video


def run(tmp_path, scenario):
    ix = Indexer()
    path = generate_video(str(tmp_path / f"{scenario}.mp4"), scenario)
    stats = process_video(path, ix, scenario)
    return ix, stats


def rules_of(ix):
    return {a["rule"] for a in ix.get_alerts()}


def test_normal_flight_no_alerts(tmp_path):
    ix, stats = run(tmp_path, "normal")
    assert stats["frames_indexed"] >= 29 and ix.get_alerts() == []
    assert ix.search_frames("vehicle")


def test_intrusion_detected(tmp_path):
    ix, _ = run(tmp_path, "intrusion")
    assert "person_in_restricted_zone" in rules_of(ix) and "loitering" in rules_of(ix)


def test_night_vehicle(tmp_path):
    ix, _ = run(tmp_path, "night")
    assert "vehicle_after_hours" in rules_of(ix)


def test_low_altitude(tmp_path):
    ix, _ = run(tmp_path, "low_altitude")
    assert rules_of(ix) == {"low_altitude"}


def test_emergency(tmp_path):
    ix, _ = run(tmp_path, "emergency")
    assert "emergency_battery" in rules_of(ix)
    assert any(a["severity"] == "critical" for a in ix.get_alerts())


def test_agent_answers_and_followups(tmp_path):
    ix, _ = run(tmp_path, "intrusion")
    ag = Agent(ix)
    assert "person" in ag.ask("When did the person appear?")
    follow = ag.ask("Were there any alerts then?")      # pronoun -> reuses context
    assert "restricted zone" in follow
    assert "alerts raised" in ag.summarize()


def test_agent_no_match(tmp_path):
    ix, _ = run(tmp_path, "normal")
    assert "no matching" in Agent(ix).ask("Did you see a person?").lower()
