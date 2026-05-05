"""
PromptMuse — Streamlit Main App (Home / Dashboard entry point)
"""
import sys
import os
from pathlib import Path

# Make frontend package importable from any working directory
sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st

# Page configuration — must be FIRST Streamlit call
st.set_page_config(
    page_title="PromptMuse — Prompt Engineering Assistant",
    page_icon="",
    layout="wide",
    initial_sidebar_state="expanded",
)

from frontend.api_client import health_check, get_dashboard_stats
from frontend.components.auth_guard import require_auth

require_auth()

# ---------------------------------------------------------------------------
# Styles
# ---------------------------------------------------------------------------

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    /* Dark gradient background */
    .stApp {
        background: linear-gradient(135deg, #0f0f1a 0%, #1a1a2e 50%, #16213e 100%);
        color: #e2e8f0;
    }

    /* Sidebar */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1e1e3f 0%, #16213e 100%);
        border-right: 1px solid #2d2d5e;
    }

    /* Cards / containers */
    [data-testid="stMetric"] {
        background: rgba(255,255,255,0.05);
        border: 1px solid rgba(255,255,255,0.1);
        border-radius: 12px;
        padding: 1rem;
    }

    /* Metric value */
    [data-testid="stMetricValue"] {
        color: #a78bfa !important;
        font-weight: 700;
    }

    /* Buttons */
    .stButton > button {
        background: linear-gradient(135deg, #6d28d9, #4f46e5);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.5rem 1.5rem;
        font-weight: 600;
        transition: all 0.2s;
    }

    .stButton > button:hover {
        background: linear-gradient(135deg, #7c3aed, #6366f1);
        transform: translateY(-1px);
        box-shadow: 0 4px 15px rgba(109, 40, 217, 0.4);
    }

    /* Text inputs */
    .stTextArea textarea, .stTextInput input {
        background: rgba(255,255,255,0.05) !important;
        border: 1px solid rgba(255,255,255,0.15) !important;
        border-radius: 8px !important;
        color: #e2e8f0 !important;
    }

    /* Selectbox */
    .stSelectbox > div > div {
        background: rgba(255,255,255,0.05) !important;
        border: 1px solid rgba(255,255,255,0.15) !important;
        border-radius: 8px !important;
    }

    /* Sliders */
    .stSlider > div > div > div {
        background: #6d28d9 !important;
    }

    /* Info/success/warning/error boxes */
    .stAlert {
        border-radius: 10px !important;
    }

    /* Expander */
    .streamlit-expanderHeader {
        background: rgba(255,255,255,0.03) !important;
        border-radius: 8px !important;
    }

    /* Hide default Streamlit footer */
    footer { visibility: hidden; }

    /* Custom hero section */
    .hero-title {
        font-size: 3.5rem;
        font-weight: 800;
        background: linear-gradient(135deg, #a78bfa, #60a5fa, #34d399);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        margin-bottom: 0.5rem;
    }

    .hero-subtitle {
        font-size: 1.2rem;
        color: #94a3b8;
        margin-bottom: 2rem;
    }

    .stat-card {
        background: rgba(255,255,255,0.04);
        border: 1px solid rgba(167,139,250,0.2);
        border-radius: 16px;
        padding: 1.5rem;
        text-align: center;
        transition: all 0.2s;
    }

    .stat-card:hover {
        border-color: rgba(167,139,250,0.5);
        box-shadow: 0 0 20px rgba(109, 40, 217, 0.15);
    }

    .stat-number {
        font-size: 2.5rem;
        font-weight: 700;
        color: #a78bfa;
    }

    .stat-label {
        color: #94a3b8;
        font-size: 0.9rem;
        margin-top: 0.25rem;
    }

    .feature-card {
        background: rgba(255,255,255,0.03);
        border: 1px solid rgba(255,255,255,0.08);
        border-radius: 12px;
        padding: 1.25rem;
        margin-bottom: 0.75rem;
        transition: all 0.2s;
    }

    .feature-card:hover {
        border-color: rgba(167,139,250,0.3);
        background: rgba(167,139,250,0.05);
    }

    .badge {
        display: inline-block;
        background: rgba(109, 40, 217, 0.2);
        border: 1px solid rgba(109, 40, 217, 0.4);
        color: #a78bfa;
        border-radius: 20px;
        padding: 0.15rem 0.75rem;
        font-size: 0.8rem;
        font-weight: 500;
    }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

with st.sidebar:
    st.markdown("##  PromptMuse")
    st.markdown("*Intelligent Prompt Engineering*")
    st.divider()

    # Backend status
    with st.spinner("Checking backend..."):
        health = health_check()

    if health:
        st.success(" Backend connected")
        st.caption(f"Provider: **{health.get('llm_provider', 'groq').upper()}**")
        st.caption(f"Model: `{health.get('groq_model', 'llama3-8b-8192')}`")
    else:
        st.error(" Backend offline")
        st.info("Run: `uvicorn backend.main:app --reload`")

    st.divider()
    st.markdown("""
    **Navigation**
    -  Home (this page)
    -  Playground
    -  Templates
    -  Optimizer
    -  Comparison
    -  Library
    -  Dashboard
    """)
    st.divider()
    st.caption("v1.0.0 · Built with FastAPI + Streamlit")


# ---------------------------------------------------------------------------
# Hero Section
# ---------------------------------------------------------------------------

st.markdown('<div class="hero-title"> PromptMuse</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="hero-subtitle">Your intelligent prompt engineering assistant — '
    'write, test, optimize, compare, score, and track prompts for LLMs.</div>',
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Quick Stats
# ---------------------------------------------------------------------------

stats = get_dashboard_stats()

col1, col2, col3, col4 = st.columns(4)
metrics = [
    ("", stats.get("total_experiments", 0) if stats else 0, "Experiments Run"),
    ("", stats.get("total_prompts_saved", 0) if stats else 0, "Prompts Saved"),
    ("", f"{stats.get('avg_score', 0):.1f}/10" if stats else "0/10", "Avg Score"),
    ("", f"{stats.get('avg_latency_ms', 0):.0f}ms" if stats else "0ms", "Avg Latency"),
]

for col, (icon, value, label) in zip([col1, col2, col3, col4], metrics):
    with col:
        st.markdown(f"""
        <div class="stat-card">
            <div style="font-size:2rem">{icon}</div>
            <div class="stat-number">{value}</div>
            <div class="stat-label">{label}</div>
        </div>
        """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Features Overview
# ---------------------------------------------------------------------------

st.markdown("###  What can you do?")

features = [
    ("", "Prompt Playground", "Test prompts with full parameter control — model, temperature, max tokens, top_p."),
    ("", "Templates", "Start from expert-crafted templates for summarization, Q&A, classification, extraction & more."),
    ("", "Optimizer", "Let AI rewrite your prompts for clarity, specificity, creativity, structure, or conciseness."),
    ("", "Comparison", "Run multiple prompt variants side-by-side and compare outputs at a glance."),
    ("", "Scoring", "Score prompts across 6 dimensions: relevance, clarity, structure, tone, hallucination risk & efficiency."),
    ("", "Library", "Save, tag, search, and retrieve prompts. Powered by FAISS semantic search."),
]

col_a, col_b = st.columns(2)
for i, (icon, title, desc) in enumerate(features):
    with (col_a if i % 2 == 0 else col_b):
        st.markdown(f"""
        <div class="feature-card">
            <span style="font-size:1.5rem">{icon}</span>
            <strong style="color:#a78bfa; margin-left:0.5rem">{title}</strong>
            <p style="color:#94a3b8; margin:0.5rem 0 0 0; font-size:0.9rem">{desc}</p>
        </div>
        """, unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Recent Activity
# ---------------------------------------------------------------------------

if stats and stats.get("recent_experiments"):
    st.markdown("###  Recent Activity")
    recent = stats["recent_experiments"][:5]
    for exp in recent:
        from frontend.components.cards import task_type_icon
        icon = task_type_icon(exp["task_type"])
        with st.expander(
            f"{icon} {exp['prompt_preview'][:80]} — `{exp['model']}` · {exp['created_at'][:16]}",
            expanded=False,
        ):
            c1, c2, c3 = st.columns(3)
            c1.metric("Latency", f"{exp.get('latency_ms', 0):.0f}ms")
            c2.metric("Tokens", exp.get("total_tokens", 0))
            c3.metric("Task", exp.get("task_type", "custom"))


st.divider()
if st.button("Next: Playground ->", use_container_width=True):
    st.switch_page("pages/1_playground.py")
