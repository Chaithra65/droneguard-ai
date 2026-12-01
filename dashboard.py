"""Streamlit dashboard. Run: streamlit run dashboard.py"""
import tempfile, os
import pandas as pd
import streamlit as st
from app.agent import Agent, get_llm
from app.indexer import Indexer
from app.pipeline import process_video
from app.synthetic import generate_video
from app.telemetry import SCENARIOS
from app.vision import get_captioner

st.set_page_config(page_title="DroneGuard AI", layout="wide")
st.title("🚁 DroneGuard AI")

if "ix" not in st.session_state:
    st.session_state.ix = Indexer()
    st.session_state.agent = Agent(st.session_state.ix, get_llm())
    st.session_state.chat = []
ix, agent = st.session_state.ix, st.session_state.agent

with st.sidebar:
    st.header("Ingest")
    scenario = st.selectbox("Scenario", SCENARIOS, index=1)
    cap_kind = st.radio("Captioner", ["mock", "blip"], help="blip downloads a ~1GB model")
    upload = st.file_uploader("Video (optional)", type=["mp4", "avi", "mov"])
    if st.button("Run analysis", type="primary"):
        ix.reset()
        if upload:
            path = os.path.join(tempfile.mkdtemp(), upload.name)
            open(path, "wb").write(upload.read())
        else:
            path = generate_video(os.path.join(tempfile.mkdtemp(), "s.mp4"), scenario)
        with st.spinner("Analysing frames..."):
            st.success(process_video(path, ix, scenario, get_captioner(cap_kind)))
    st.caption("LLM: " + ("connected" if agent.llm else "none (rule-based fallback)"))

frames = pd.DataFrame(ix.search_frames())
alerts = pd.DataFrame(ix.get_alerts())
c1, c2, c3 = st.columns(3)
c1.metric("Frames indexed", len(frames))
c2.metric("Alerts", len(alerts))
c3.metric("Critical/High", int(alerts.severity.isin(["high", "critical"]).sum()) if len(alerts) else 0)

t1, t2, t3, t4 = st.tabs(["Telemetry", "Frames", "Alerts", "Ask the agent"])
with t1:
    if len(frames):
        st.line_chart(frames.set_index("ts")[["alt", "battery"]])
        st.map(frames.rename(columns={"lon": "longitude", "lat": "latitude"})[["latitude", "longitude"]])
with t2:
    obj = st.selectbox("Filter by object", ["(any)", "person", "vehicle"])
    if len(frames):
        df = frames if obj == "(any)" else pd.DataFrame(ix.search_frames(obj))
        st.dataframe(df, use_container_width=True)
with t3:
    st.dataframe(alerts, use_container_width=True) if len(alerts) else st.info("No alerts.")
with t4:
    if st.button("Summarize video"):
        st.session_state.chat.append(("Summarize", agent.summarize()))
    q = st.chat_input("e.g. When did the person appear? ... and the vehicle?")
    if q:
        st.session_state.chat.append((q, agent.ask(q)))
    for u, a in st.session_state.chat:
        st.chat_message("user").write(u)
        st.chat_message("assistant").write(a)
