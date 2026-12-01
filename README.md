# DroneGuard AI 🚁

**Drone Security Analyst Agent – Intelligent Video and Telemetry Monitoring**

DroneGuard AI is a Python-based drone surveillance prototype that analyzes video frames and simulated drone telemetry, identifies configured security events, generates alerts, maintains a searchable event history, and answers questions about monitoring results.

## Features

- Video frame extraction using OpenCV at 1 frame per second.
- Two captioning approaches: MockCaptioner and BLIPCaptioner.
- Simulated drone telemetry: timestamp, GPS coordinates, altitude, and battery level.
- Rule-based security alert generation.
- SQLite-based frame and alert indexing.
- Search frames by detected object and time.
- Interactive Streamlit monitoring dashboard.
- FastAPI backend endpoints.
- Rule-based question answering using indexed monitoring information.
- Five monitoring scenarios: Normal, Intrusion, Night, Low Altitude, and Emergency.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Main implementation |
| OpenCV | Video processing and frame extraction |
| PyTorch | BLIP model execution |
| Transformers | Pretrained BLIP image-captioning model |
| NumPy | Image processing operations |
| SQLite | Frame and alert storage |
| FastAPI | Backend API |
| Streamlit | Interactive dashboard |
| Pytest | Automated testing |

## Quick Start

### 1. Clone the repository

```bash
git clone https://github.com/Chaithra65/droneguard-ai.git
cd droneguard-ai
```

### 2. Create and activate a virtual environment

**Windows PowerShell:**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**Linux/macOS:**

```bash
python -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run automated tests

```bash
pytest -v
```

The project includes 18 automated test cases.

### 5. Start the dashboard

```bash
streamlit run dashboard.py
```

Open the local dashboard at:

`http://localhost:8501`

### 6. Start the API (optional)

```bash
uvicorn app.api:app --reload
```

API documentation:

`http://127.0.0.1:8000/docs`

## Architecture

```text
        Synthetic Drone Video
                 |
                 v
       OpenCV Frame Extraction
             (1 FPS)
                 |
                 v
       Vision and Captioning
       /                 \
 MockCaptioner       BLIPCaptioner
       \                 /
        Object Information
                 |
                 |
 Simulated Drone Telemetry
 (GPS, Time, Altitude, Battery)
                 |
                 v
          Monitoring Pipeline
                 |
                 v
          Security Rule Engine
                 |
                 v
           Alert Generation
                 |
                 v
            SQLite Index
          /              \
         v                v
 Streamlit Dashboard   Agent Q&A
                         |
                 Rule-Based Retrieval
```

## Project Structure

```text
droneguard-ai/
│
├── app/
│   ├── telemetry.py
│   ├── synthetic.py
│   ├── rules.py
│   ├── api.py
│   ├── indexer.py
│   ├── vision.py
│   ├── agent.py
│   └── pipeline.py
│
├── scripts/
│   └── generate_sample_video.py
│
├── tests/
│   ├── conftest.py
│   ├── test_rules.py
│   ├── test_api.py
│   ├── test_scenarios.py
│   └── test_indexer.py
│
├── data/
│   ├── sample_intrusion.mp4
│   └── sample_normal.mp4
│
├── dashboard.py
├── requirements.txt
├── requirements-blip.txt
├── README.md
└── .gitignore
```

## Security Rules

| Security Rule | Severity | Trigger Condition |
|---|---|---|
| Person in restricted zone | High | Person detected while drone is within the configured restricted zone |
| Vehicle after hours | Medium | Vehicle detected between 22:00 and 05:00 |
| Loitering | Medium | Person appears in three consecutive sampled frames |
| Low altitude | Medium | Drone altitude falls below 10 metres |
| Emergency battery | High/Critical | Battery falls below 15%; critical when altitude is also below 10 metres |

## Monitoring Scenarios

The prototype supports five scenarios:

1. **Normal:** Regular monitoring without major security violations.
2. **Intrusion:** Simulated entry into a restricted geographical zone.
3. **Night:** Vehicle detection during configured night-time hours.
4. **Low Altitude:** Drone altitude falls below the minimum safe threshold.
5. **Emergency:** Low battery and simulated descent conditions.

## Captioning Approaches

### MockCaptioner

A lightweight baseline that uses colour-based image processing to identify synthetic video markers. Red markers represent people and blue markers represent vehicles.

### BLIPCaptioner

Uses the pretrained Salesforce BLIP image-captioning model to generate natural-language descriptions of video frames.

For the synthetic test videos, marker-based fallback detection is combined with BLIP caption information to consistently identify the test objects.

BLIP is an image-captioning model, not a dedicated object detector.

## Experimental Comparison

The same synthetic intrusion video was processed using both captioning approaches.

| Metric | MockCaptioner | BLIPCaptioner |
|---|---:|---:|
| Frames processed | 30 | 30 |
| Alerts generated | 18 | 18 |
| Critical/High alerts | 10 | 10 |
| Person marker identified | Yes | Yes |
| Vehicle marker identified | Yes | Yes |

These results apply to the controlled synthetic test video and should not be interpreted as real-world object-detection accuracy.

## Database and Agent

SQLite stores processed frame information, including timestamps, GPS coordinates, altitude, battery percentage, captions, detected objects, and alert levels.

The agent provides a question-and-answer interface using rule-based retrieval from indexed frames and alerts.

Example questions:

- What alerts were generated?
- Were any persons detected?
- When did the person appear?

The current prototype uses deterministic retrieval and does not require an external LLM API key.

## Testing

Automated testing is implemented using Pytest.

**Test result: 18 passed.**

The tests cover:

- Security rule evaluation.
- Restricted-zone detection.
- Night-time vehicle alerts.
- Low-altitude and emergency conditions.
- Loitering detection.
- SQLite frame and alert searching.
- API functionality.
- Monitoring scenario workflows.
- Agent question answering.

## Design Decisions

- **Modular architecture:** Separates video processing, telemetry, vision, rule evaluation, storage, and user interaction.
- **Pluggable captioning:** Supports a lightweight mock baseline and a pretrained image-captioning model.
- **Retrieval-based Q&A:** Uses indexed information to provide grounded answers.
- **Graceful fallback:** The prototype can run without external LLM credentials.
- **Frame sampling:** One frame per second reduces processing requirements.

## Limitations and Future Improvements

Current limitations:

- Uses synthetic video and simulated telemetry rather than a live drone connection.
- Marker-based detection is designed for synthetic test videos.
- BLIP captions may not identify all objects correctly.
- Restricted-zone coordinates are currently hard-coded.
- Question answering uses rule-based retrieval.

Future improvements:

- Integrate live drone telemetry and video streaming.
- Implement dedicated object detectors such as YOLO.
- Improve temporal event analysis and alert prioritization.
- Add LLM-based conversational reasoning.
- Support cloud-based storage and scalable monitoring.

## Author

**Project:** DroneGuard AI – Drone Security Analyst Agent  
**Repository:** https://github.com/Chaithra65/droneguard-ai
