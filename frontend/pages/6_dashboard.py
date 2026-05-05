"""
Dashboard — analytics, score trends, activity charts, and experiment statistics.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import streamlit as st
from frontend.components.auth_guard import require_auth
require_auth()

import pandas as pd
from frontend.api_client import get_dashboard_stats
from frontend.components.cards import task_type_icon
from frontend.components.sidebar import render_sidebar

st.set_page_config(page_title="Dashboard — PromptMuse", page_icon="", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
.stApp { background: linear-gradient(135deg, #0f0f1a 0%, #1a1a2e 50%, #16213e 100%); color: #e2e8f0; }
[data-testid="stSidebar"] { background: linear-gradient(180deg, #1e1e3f 0%, #16213e 100%); border-right: 1px solid #2d2d5e; }
.stButton > button { background: linear-gradient(135deg, #6d28d9, #4f46e5); color: white; border: none; border-radius: 8px; font-weight: 600; }
[data-testid="stMetricValue"] { color: #a78bfa !important; font-weight: 700; }
[data-testid="stMetric"] { background: rgba(255,255,255,0.04); border: 1px solid rgba(255,255,255,0.08); border-radius: 12px; padding: 1rem; }
.kpi-card { background: rgba(255,255,255,0.04); border: 1px solid rgba(167,139,250,0.2); border-radius: 16px; padding: 1.5rem; text-align: center; }
.kpi-value { font-size: 2.2rem; font-weight: 700; color: #a78bfa; }
.kpi-label { color: #94a3b8; font-size: 0.85rem; margin-top: 0.25rem; }
footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

render_sidebar("6_dashboard")

st.markdown("#  Dashboard")
st.markdown("*Overview of your prompt engineering activity, scores, and trends.*")
st.divider()

col_hdr, col_refresh = st.columns([5, 1])
with col_refresh:
    refresh = st.button(" Refresh", key="dash_refresh")

with st.spinner("Loading dashboard..."):
    stats = get_dashboard_stats()

if not stats:
    st.error("Could not load dashboard. Make sure the backend is running.")
    st.stop()

# ---------------------------------------------------------------------------
# Top KPI metrics
# ---------------------------------------------------------------------------

c1, c2, c3, c4, c5 = st.columns(5)

kpis = [
    (c1, "", stats["total_experiments"], "Experiments Run"),
    (c2, "", stats["total_prompts_saved"], "Prompts Saved"),
    (c3, "", f"{stats['avg_score']:.1f}/10", "Avg Quality Score"),
    (c4, "", f"{stats['avg_latency_ms']:.0f}ms", "Avg Latency"),
    (c5, "", f"{stats['total_tokens_used']:,}", "Total Tokens"),
]

for col, icon, value, label in kpis:
    with col:
        st.markdown(f"""
        <div class="kpi-card">
            <div style="font-size:1.8rem;">{icon}</div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-label">{label}</div>
        </div>
        """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Charts row
# ---------------------------------------------------------------------------

col_dist, col_trend = st.columns([1, 1], gap="large")

with col_dist:
    st.markdown("###  Task Type Distribution")
    dist = stats.get("task_type_distribution", [])
    if dist:
        try:
            import plotly.express as px
            import plotly.graph_objects as go

            df_dist = pd.DataFrame(dist)
            df_dist.columns = ["Task Type", "Count"]
            fig = px.bar(
                df_dist,
                x="Task Type",
                y="Count",
                color="Count",
                color_continuous_scale=["#4f46e5", "#a78bfa", "#c4b5fd"],
                template="plotly_dark",
            )
            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                coloraxis_showscale=False,
                margin=dict(l=0, r=0, t=20, b=0),
                height=280,
                font=dict(color="#94a3b8"),
                xaxis=dict(gridcolor="#2d2d5e"),
                yaxis=dict(gridcolor="#2d2d5e"),
            )
            fig.update_traces(marker_line_width=0)
            st.plotly_chart(fig, use_container_width=True)
        except ImportError:
            df_dist = pd.DataFrame(dist)
            df_dist.columns = ["Task Type", "Count"]
            df_dist = df_dist.set_index("Task Type")
            st.bar_chart(df_dist, use_container_width=True, color="#a78bfa")
    else:
        st.info("No task data yet. Run some prompts to see distribution.")

with col_trend:
    st.markdown("###  Score Trend")
    trend = stats.get("score_trend", [])
    if trend:
        try:
            import plotly.graph_objects as go
            df_trend = pd.DataFrame(trend)
            fig2 = go.Figure()
            fig2.add_trace(go.Scatter(
                y=df_trend["score"],
                mode="lines+markers",
                line=dict(color="#34d399", width=2),
                marker=dict(size=6, color="#34d399"),
                fill="tozeroy",
                fillcolor="rgba(52,211,153,0.08)",
                name="Overall Score",
            ))
            fig2.add_hline(y=7, line_dash="dot", line_color="#fbbf24",
                           annotation_text="Good (7.0)", annotation_position="bottom right",
                           annotation_font_color="#fbbf24")
            fig2.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                yaxis=dict(range=[0, 10], gridcolor="#2d2d5e"),
                xaxis=dict(title="Run #", gridcolor="#2d2d5e"),
                showlegend=False,
                margin=dict(l=0, r=0, t=20, b=0),
                height=280,
                font=dict(color="#94a3b8"),
            )
            st.plotly_chart(fig2, use_container_width=True)
        except ImportError:
            df_trend = pd.DataFrame(trend)
            df_trend["index"] = range(len(df_trend))
            df_trend = df_trend.set_index("index")
            st.line_chart(df_trend[["score"]], use_container_width=True, color="#34d399")
    else:
        st.info("No scores yet. Score some outputs in the Playground to see trends.")

st.divider()

# ---------------------------------------------------------------------------
# Recent experiments table
# ---------------------------------------------------------------------------

st.markdown("###  Recent Experiments")
recent = stats.get("recent_experiments", [])

if not recent:
    st.info("No experiments yet. Head to the Playground to get started!")
else:
    # Build clean dataframe
    rows = []
    for exp in recent:
        rows.append({
            "ID": exp["id"],
            "Prompt Preview": exp["prompt_preview"],
            "Model": exp["model"],
            "Task": f"{task_type_icon(exp['task_type'])} {exp['task_type']}",
            "Latency (ms)": f"{exp.get('latency_ms', 0):.0f}",
            "Tokens": exp.get("total_tokens", 0),
            "Time": exp["created_at"][:16],
        })
    df_recent = pd.DataFrame(rows)
    st.dataframe(df_recent, use_container_width=True, hide_index=True)

# ---------------------------------------------------------------------------
# Token usage insight
# ---------------------------------------------------------------------------

if stats["total_tokens_used"] > 0:
    st.divider()
    st.markdown("###  Usage Insights")
    ia, ib, ic = st.columns(3)

    total_exp = stats["total_experiments"]
    total_saved = stats["total_prompts_saved"]
    total_scored = stats["total_scores"]

    with ia:
        avg_tok = stats["total_tokens_used"] / max(total_exp, 1)
        st.metric("Avg Tokens / Run", f"{avg_tok:,.0f}")

    with ib:
        save_rate = (total_saved / max(total_exp, 1)) * 100
        st.metric("Library Save Rate", f"{save_rate:.1f}%")

    with ic:
        score_rate = (total_scored / max(total_exp, 1)) * 100
        st.metric("Scoring Rate", f"{score_rate:.1f}%")


st.divider()
if st.button("Next: Home ->", use_container_width=True):
    st.switch_page("app.py")
