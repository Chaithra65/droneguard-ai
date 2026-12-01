from fastapi.testclient import TestClient
from app.api import app

client = TestClient(app)


def test_api_flow():
    r = client.post("/ingest/sample", params={"scenario": "intrusion"})
    assert r.status_code == 200 and r.json()["alerts"] > 0
    assert client.get("/alerts", params={"min_severity": "high"}).json()
    assert client.get("/frames", params={"obj": "person"}).json()
    assert "person" in client.post("/ask", params={"question": "When did the person appear?"}).json()["answer"]
    assert client.get("/summary").json()["summary"]


def test_bad_scenario():
    assert client.post("/ingest/sample", params={"scenario": "nope"}).status_code == 400
