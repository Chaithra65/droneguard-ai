from datetime import datetime
from app.rules import RuleEngine
from app.telemetry import Telemetry


def tel(lat=12.9716, lon=77.5946, alt=45, battery=90, hour=14):
    return Telemetry(datetime(2026, 12, 1, hour, 0, 0), lat, lon, alt, battery)


def rules(alerts):
    return {a.rule for a in alerts}


def test_normal_no_alerts():
    assert RuleEngine().evaluate(tel(), ["vehicle"]) == []


def test_person_in_restricted_zone_is_high():
    a = RuleEngine().evaluate(tel(lat=12.9720, lon=77.5951), ["person"])
    assert rules(a) == {"person_in_restricted_zone"} and a[0].severity == "high"


def test_person_outside_zone_ok():
    assert RuleEngine().evaluate(tel(), ["person"]) == []


def test_vehicle_after_hours():
    assert "vehicle_after_hours" in rules(RuleEngine().evaluate(tel(hour=23), ["vehicle"]))


def test_low_altitude():
    assert "low_altitude" in rules(RuleEngine().evaluate(tel(alt=4), []))


def test_emergency_battery_critical_when_low_and_near_ground():
    a = RuleEngine().evaluate(tel(alt=2, battery=8), [])
    assert any(x.rule == "emergency_battery" and x.severity == "critical" for x in a)


def test_loitering_after_n_frames():
    e = RuleEngine()
    results = [rules(e.evaluate(tel(), ["person"])) for _ in range(3)]
    assert "loitering" not in results[1] and "loitering" in results[2]
