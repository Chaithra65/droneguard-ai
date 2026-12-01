"""Context-aware agent: retrieve from SQLite first, then (optionally) let an LLM answer.

Works without any API key via a rule-based fallback. Keeps conversation memory so
follow-up questions ("what about the vehicle?", "when did it leave?") reuse context.
"""
from __future__ import annotations
import os
import re
from .indexer import Indexer
from .vision import extract_objects

PRONOUNS = {"it", "they", "that", "then", "there", "those", "them", "again"}


def get_llm():
    """Return a LangChain chat model if a key + package is available, else None."""
    try:
        if os.getenv("ANTHROPIC_API_KEY"):
            from langchain_anthropic import ChatAnthropic
            return ChatAnthropic(model=os.getenv("LLM_MODEL", "claude-sonnet-5-5"), max_tokens=600)
        if os.getenv("OPENAI_API_KEY"):
            from langchain_openai import ChatOpenAI
            return ChatOpenAI(model=os.getenv("LLM_MODEL", "gpt-4o-mini"))
    except ImportError:
        pass
    return None


def parse_time(q: str) -> tuple[str, str] | None:
    """Extract a time of day ('2 PM', '14:30') -> (from, to) +/- 30 min window."""
    m = re.search(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b", q, re.I)
    if m:
        h, mi = int(m.group(1)) % 12 + (12 if m.group(3).lower() == "pm" else 0), int(m.group(2) or 0)
    else:
        m = re.search(r"\b(\d{1,2}):(\d{2})\b", q)
        if not m:
            return None
        h, mi = int(m.group(1)), int(m.group(2))
    total = h * 60 + mi
    lo, hi = max(0, total - 30), min(24 * 60 - 1, total + 30)
    return f"{lo // 60:02d}:{lo % 60:02d}:00", f"{hi // 60:02d}:{hi % 60:02d}:59"


class Agent:
    def __init__(self, indexer: Indexer, llm=None):
        self.ix, self.llm = indexer, llm
        self.history: list[tuple[str, str]] = []
        self.ctx: dict = {}

    def _retrieve(self, q: str) -> dict:
        objs, rng = extract_objects(q), parse_time(q)
        words = set(re.findall(r"[a-z]+", q.lower()))
        is_summary = bool(re.search(r"summar|overview", q, re.I))
        if not objs and not rng and not is_summary and words & PRONOUNS:
            objs, rng = self.ctx.get("objects", []), self.ctx.get("range")
        self.ctx = {"objects": objs, "range": rng}
        frames = []
        for o in (objs or [None]):
            frames += self.ix.search_frames(o, *(rng or (None, None)))
        seen, uniq = set(), []
        for f in sorted(frames, key=lambda f: f["ts"]):
            if f["id"] not in seen:
                seen.add(f["id"]); uniq.append(f)
        alerts = self.ix.get_alerts()
        if rng:
            alerts = [a for a in alerts if rng[0] <= a["ts"][11:19] <= rng[1]]
        return {"frames": uniq, "alerts": alerts, "objects": objs, "range": rng}

    def ask(self, q: str) -> str:
        data = self._retrieve(q)
        ans = None
        if self.llm:
            try:
                ans = self._llm_answer(q, data)
            except Exception:  # network/key errors -> graceful fallback
                ans = None
        ans = ans or self._fallback(q, data)
        self.history.append((q, ans))
        return ans

    def summarize(self) -> str:
        return self.ask("Give me a summary of everything that happened")

    def _llm_answer(self, q, data) -> str:
        from langchain_core.prompts import ChatPromptTemplate
        ctx = "\n".join(f"{f['ts']} alt={f['alt']}m ({f['lat']},{f['lon']}) {f['caption']} [{f['alert_level']}]"
                        for f in (data["frames"] or self.ix.search_frames())[:60])
        al = "\n".join(f"{a['ts']} {a['severity']} {a['rule']}: {a['reason']}" for a in data["alerts"][:40])
        hist = "\n".join(f"Q: {a}\nA: {b}" for a, b in self.history[-3:])
        prompt = ChatPromptTemplate.from_messages([
            ("system", "You are DroneGuard AI. Answer ONLY from the drone event log. "
                       "If the log lacks the answer, say so. Be concise."),
            ("human", "Previous turns:\n{hist}\n\nFrames:\n{ctx}\n\nAlerts:\n{al}\n\nQuestion: {q}")])
        return (prompt | self.llm).invoke({"hist": hist, "ctx": ctx, "al": al, "q": q}).content

    def _fallback(self, q, data) -> str:
        frames, alerts = data["frames"], data["alerts"]
        if re.search(r"summar|overview|what happened", q, re.I) and not data["objects"]:
            allf = self.ix.search_frames()
            if not allf:
                return "No frames have been indexed yet."
            seen = sorted({o for f in allf for o in f["objects"]})
            out = [f"Flight covered {allf[0]['ts'][11:19]} to {allf[-1]['ts'][11:19]} ({len(allf)} frames).",
                   "Objects seen: " + (", ".join(seen) or "none") + "."]
            all_alerts = self.ix.get_alerts()
            if all_alerts:
                out.append(f"{len(all_alerts)} alerts raised ({', '.join(sorted({a['rule'] for a in all_alerts}))}).")
            else:
                out.append("No security alerts were raised.")
            return " ".join(out)
        if re.search(r"alert|suspicious|danger|threat", q, re.I):
            if not alerts:
                return "No alerts found for that query."
            return "Alerts: " + "; ".join(f"[{a['severity']}] {a['ts'][11:19]} {a['reason']}" for a in alerts[:8])
        if not frames:
            return "I found no matching frames in the event log."
        first, last = frames[0], frames[-1]
        what = ", ".join(data["objects"]) or "activity"
        return (f"Found {len(frames)} frame(s) with {what} between {first['ts'][11:19]} and "
                f"{last['ts'][11:19]}. First: \"{first['caption']}\" at ({first['lat']}, {first['lon']}), "
                f"altitude {first['alt']} m.")
