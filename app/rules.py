"""Security rule engine. Each rule returns zero or more Alerts."""
from __future__ import annotations
from collections import deque
from dataclasses import dataclass
from .telemetry import Telemetry

SEVERITY_ORDER = {"none": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}

# Restricted zone (lat_min, lat_max, lon_min, lon_max)
RESTRICTED_ZONE = (12.9718, 12.9722, 77.5949, 77.5953)
NIGHT_HOURS = (22, 5)       # 22:00 - 05:00
MIN_SAFE_ALT = 10.0
LOW_BATTERY = 15.0
LOITER_FRAMES = 3


@dataclass
class Alert:
    rule: str
    severity: str
    reason: str
    timestamp: str


def in_zone(t: Telemetry, zone=RESTRICTED_ZONE) -> bool:
    return zone[0] <= t.lat <= zone[1] and zone[2] <= t.lon <= zone[3]


def is_night(hour: int) -> bool:
    return hour >= NIGHT_HOURS[0] or hour < NIGHT_HOURS[1]


class RuleEngine:
    def __init__(self, zone=RESTRICTED_ZONE, loiter_frames: int = LOITER_FRAMES):
        self.zone = zone
        self.history: deque[set[str]] = deque(maxlen=loiter_frames)
        self.loiter_frames = loiter_frames

    def evaluate(self, t: Telemetry, objects: list[str]) -> list[Alert]:
        ts, objs, alerts = t.timestamp.isoformat(), set(objects), []

        def add(rule, sev, why):
            alerts.append(Alert(rule, sev, why, ts))

        if "person" in objs and in_zone(t, self.zone):
            add("person_in_restricted_zone", "high", "Person detected inside restricted zone")
        if "vehicle" in objs and is_night(t.timestamp.hour):
            add("vehicle_after_hours", "medium", f"Vehicle detected at {t.timestamp:%H:%M} (after hours)")
        if t.alt < MIN_SAFE_ALT:
            add("low_altitude", "medium", f"Altitude {t.alt} m below safe minimum {MIN_SAFE_ALT} m")
        if t.battery < LOW_BATTERY:
            sev = "critical" if t.alt < MIN_SAFE_ALT else "high"
            add("emergency_battery", sev, f"Battery at {t.battery}%: return to home / emergency landing")

        self.history.append(objs)
        if len(self.history) == self.loiter_frames:
            common = set.intersection(*self.history) & {"person"}
            for o in sorted(common):
                add("loitering", "medium", f"{o} present in {self.loiter_frames} consecutive frames")
        return alerts


def max_severity(alerts: list[Alert]) -> str:
    return max((a.severity for a in alerts), key=SEVERITY_ORDER.get, default="none")
