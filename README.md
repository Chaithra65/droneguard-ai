# DroneGuard AI 🚁

Intelligent drone surveillance: analyses video frames + telemetry, keeps a searchable
event history, detects suspicious activity and answers natural-language questions about
what the drone saw.

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest -q                                              # 18 tests, ~2s, no model downloads
streamlit run dashboard.py                             # dashboard (pick a scenario -> Run analysis)
uvicorn app.api:app --reload                           # API docs at http://127.0.0.1:8000/docs
```

Optional real vision model (BLIP): `pip install -r requirements-blip.txt`, then choose
**blip** in the dashboard sidebar (~1 GB download on first use, slow on CPU).
Optional LLM agent: copy `.env.example` to `.env` and set `ANTHROPIC_API_KEY` or `OPENAI_API_KEY`
(without a key the agent uses a deterministic rule-based fallback).

## Architecture

```
video ──► OpenCV sampler (1 fps) ──► Captioner (BLIP | Mock) ──► objects + caption ─┐
telemetry simulator (time, lat/lon, alt, battery) ─────────────────────────────────┤
                                                                                   ▼
                                             Rule engine ──► alerts ──► SQLite index (frames, alerts)
                                                                                   │
                         Streamlit dashboard ◄──── FastAPI ◄──── Agent (retrieve ► LLM/fallback, memory)
```

| Module | Responsibility |
|---|---|
| `app/telemetry.py` | Simulated drone state per timestamp; 5 scenarios |
| `app/vision.py` | `Captioner` interface; `BLIPCaptioner`, `MockCaptioner`; object extraction |
| `app/rules.py` | Security rules → `Alert(rule, severity, reason)` |
| `app/indexer.py` | SQLite `frames` + `alerts` tables, search by time/object |
| `app/pipeline.py` | Video → frames → captions → rules → index |
| `app/agent.py` | Retrieval-first Q&A, conversation memory, LangChain LLM with fallback |
| `app/api.py` | `/ingest/sample`, `/ingest/video`, `/frames`, `/alerts`, `/ask`, `/summary` |
| `dashboard.py` | Telemetry charts/map, frames, alerts, chat, summarize |

## Security rules

| Rule | Severity | Trigger |
|---|---|---|
| `person_in_restricted_zone` | high | person detected while drone is over the geofence |
| `vehicle_after_hours` | medium | vehicle between 22:00–05:00 |
| `loitering` | medium | person in 3 consecutive sampled frames |
| `low_altitude` | medium | altitude < 10 m |
| `emergency_battery` | high / critical | battery < 15% (critical if also < 10 m altitude) |

## Scenarios (QA)

`normal`, `intrusion`, `night`, `low_altitude`, `emergency` — each is covered by
`tests/test_scenarios.py` end to end (video → alerts → agent answers).
Sample videos are generated synthetically (`python -m scripts.generate_sample_video intrusion`);
`data/` contains two ready-made clips.

## Agent examples

- "When did the person appear?" → time range, location, altitude from the index
- "Were there any alerts then?" → follow-up resolved from previous turn context
- "Summarize the video" → flight window, objects seen, alerts raised

## Design decisions

- **Retrieval first**: SQL filters by object/time before any LLM call, so answers are grounded and cheap.
- **Pluggable captioner**: tests and graders run without GPU/model downloads; BLIP is a drop-in.
- **Graceful degradation**: no API key or network error → rule-based answers.
- **Sampling**: 1 frame/s keeps BLIP on CPU practical.

## Limitations

- The mock captioner only recognises the synthetic video's coloured markers; real footage needs BLIP.
- BLIP captions give objects only via keyword extraction (a detector such as YOLO would be more reliable).
- Telemetry is simulated; the geofence is a single hard-coded rectangle.
- "Near the gate"-style location queries aren't supported; time and object queries are.
- Time queries match time-of-day (±30 min) regardless of date.
