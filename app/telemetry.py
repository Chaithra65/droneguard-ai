"""Simulated drone telemetry: time, location, altitude, battery."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timedelta
import math

SCENARIOS = ("normal", "intrusion", "night", "low_altitude", "emergency")
BASE_LAT, BASE_LON = 12.9716, 77.5946


@dataclass
class Telemetry:
    timestamp: datetime
    lat: float
    lon: float
    alt: float      # metres above ground
    battery: float  # percent


class TelemetrySimulator:
    """Deterministic telemetry generator driven by a scenario name."""

    def __init__(self, scenario: str = "normal", start: datetime | None = None):
        if scenario not in SCENARIOS:
            raise ValueError(f"Unknown scenario {scenario!r}; choose from {SCENARIOS}")
        self.scenario = scenario
        hour = 23 if scenario == "night" else 14
        self.start = start or datetime(2026, 12, 1, hour, 0, 0)

    def at(self, t: float) -> Telemetry:
        lat, lon = BASE_LAT, BASE_LON - 0.0003 + 0.00001 * t
        alt = 45 + 3 * math.sin(t / 5)
        battery = max(0.0, 100 - 0.05 * t)
        if self.scenario == "intrusion":
            lat, lon = BASE_LAT + 0.00003 * t, 77.5951   # flies into restricted zone
        elif self.scenario == "low_altitude" and t >= 15:
            alt = 5.0
        elif self.scenario == "emergency" and t >= 20:
            battery = 10.0
            alt = max(0.0, 45 - 4 * (t - 20))
        return Telemetry(self.start + timedelta(seconds=t), round(lat, 6),
                         round(lon, 6), round(alt, 1), round(battery, 1))
