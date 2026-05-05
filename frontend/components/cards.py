"""
Reusable Streamlit component helpers.
"""
import streamlit as st

from typing import Dict, Any


def score_badge(score: float, label: str = "") -> str:
    """Return an emoji badge based on score value (0-10)."""
    if score >= 8:
        emoji = "🟢"
    elif score >= 5:
        emoji = "🟡"
    else:
        emoji = ""
    return f"{emoji} {label}: **{score:.1f}/10**" if label else f"{emoji} **{score:.1f}/10**"


def render_score_card(scores: Dict[str, float]):
    """Render a score card with all scoring dimensions."""
    cols = st.columns(3)
    dims = [
        ("Relevance", scores.get("relevance", 0)),
        ("Clarity", scores.get("clarity", 0)),
        ("Structure", scores.get("structure", 0)),
        ("Tone Match", scores.get("tone_match", 0)),
        ("Efficiency", scores.get("efficiency", 0)),
        ("Halluc. Risk ↓", scores.get("hallucination_risk", 0)),
    ]
    for i, (label, val) in enumerate(dims):
        with cols[i % 3]:
            st.metric(label, f"{val:.1f}/10")


def render_metadata_bar(data: Dict[str, Any]):
    """Render experiment metadata as a compact info row."""
    parts = []
    if "model" in data:
        parts.append(f" `{data['model']}`")
    if "latency_ms" in data:
        parts.append(f"⏱ {data['latency_ms']:.0f}ms")
    if "total_tokens" in data:
        parts.append(f" {data['total_tokens']} tokens")
    if "temperature" in data:
        parts.append(f" temp={data['temperature']}")
    if parts:
        st.caption(" · ".join(parts))


def task_type_icon(task_type: str) -> str:
    icons = {
        "summarization": "",
        "rephrasing": "",
        "question_answering": "",
        "classification": "",
        "extraction": "",
        "brainstorming": "",
        "custom": "",
    }
    return icons.get(task_type.lower(), "")
