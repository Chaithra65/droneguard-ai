"""SQLite frame + alert index; search by time and object."""
from __future__ import annotations
import json
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS frames(
  id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, frame_idx INTEGER,
  lat REAL, lon REAL, alt REAL, battery REAL,
  caption TEXT, objects TEXT, alert_level TEXT);
CREATE TABLE IF NOT EXISTS alerts(
  id INTEGER PRIMARY KEY AUTOINCREMENT, frame_id INTEGER, ts TEXT,
  rule TEXT, severity TEXT, reason TEXT);
CREATE INDEX IF NOT EXISTS idx_frames_ts ON frames(ts);
"""


class Indexer:
    def __init__(self, path: str = ":memory:"):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    def reset(self):
        self.db.executescript("DELETE FROM frames; DELETE FROM alerts;")
        self.db.commit()

    def add_frame(self, t, frame_idx, caption, objects, alert_level, alerts=()) -> int:
        cur = self.db.execute(
            "INSERT INTO frames(ts,frame_idx,lat,lon,alt,battery,caption,objects,alert_level)"
            " VALUES(?,?,?,?,?,?,?,?,?)",
            (t.timestamp.isoformat(), frame_idx, t.lat, t.lon, t.alt, t.battery,
             caption, json.dumps(objects), alert_level))
        fid = cur.lastrowid
        for a in alerts:
            self.db.execute("INSERT INTO alerts(frame_id,ts,rule,severity,reason) VALUES(?,?,?,?,?)",
                            (fid, a.timestamp, a.rule, a.severity, a.reason))
        self.db.commit()
        return fid

    def search_frames(self, obj=None, time_from=None, time_to=None, limit=200) -> list[dict]:
        """time_from/time_to are 'HH:MM[:SS]' (time of day) or full ISO strings."""
        q, p = "SELECT * FROM frames WHERE 1=1", []
        if obj:
            q += " AND objects LIKE ?"
            p.append(f'%"{obj}"%')
        probe = time_from or time_to
        col = "time(ts)" if probe and len(probe) <= 8 else "ts"
        if time_from:
            q += f" AND {col} >= ?"; p.append(time_from)
        if time_to:
            q += f" AND {col} <= ?"; p.append(time_to)
        q += " ORDER BY ts LIMIT ?"; p.append(limit)
        rows = [dict(r) for r in self.db.execute(q, p)]
        for r in rows:
            r["objects"] = json.loads(r["objects"])
        return rows

    def get_alerts(self, min_severity=None) -> list[dict]:
        order = ["low", "medium", "high", "critical"]
        rows = [dict(r) for r in self.db.execute("SELECT * FROM alerts ORDER BY ts")]
        if min_severity:
            rows = [r for r in rows if order.index(r["severity"]) >= order.index(min_severity)]
        return rows
