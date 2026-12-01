from datetime import datetime
from app.indexer import Indexer
from app.rules import Alert
from app.telemetry import Telemetry


def test_search_by_object_and_time():
    ix = Indexer()
    for h, objs in [(13, ["vehicle"]), (14, ["person"]), (15, [])]:
        ix.add_frame(Telemetry(datetime(2026, 12, 1, h), 1, 1, 40, 90), 0, "c", objs, "none")
    assert len(ix.search_frames("person")) == 1
    assert len(ix.search_frames(time_from="13:30:00", time_to="15:30:00")) == 2
    assert len(ix.search_frames("person", "13:00:00", "13:59:59")) == 0


def test_alert_filtering():
    ix = Indexer()
    t = Telemetry(datetime(2026, 12, 1, 14), 1, 1, 40, 90)
    ix.add_frame(t, 0, "c", [], "high", [Alert("r", "high", "x", t.timestamp.isoformat()),
                                         Alert("r2", "low", "y", t.timestamp.isoformat())])
    assert len(ix.get_alerts()) == 2 and len(ix.get_alerts("high")) == 1
