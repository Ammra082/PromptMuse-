"""
Optimizer — Full cycle prompt generation, execution, evaluation, and ranking.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import streamlit as st
from frontend.components.auth_guard import require_auth
require_auth()

import pandas as pd
from frontend.api_client import auto_optimize_full_cycle, save_prompt, get_models
from frontend.components.sidebar import render_sidebar

st.set_page_config(page_title="Optimizer — PromptMuse", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
.stApp { background: linear-gradient(135deg, #0f0f1a 0%, #1a1a2e 50%, #16213e 100%); color: #e2e8f0; }
[data-testid="stSidebar"] { background: linear-gradient(180deg, #1e1e3f 0%, #16213e 100%); border-right: 1px solid #2d2d5e; }
.stButton > button { background: linear-gradient(135deg, #6d28d9, #4f46e5); color: white; border: none; border-radius: 8px; font-weight: 600; transition: all 0.2s; }
.stButton > button:hover { transform: translateY(-1px); box-shadow: 0 4px 15px rgba(109, 40, 217, 0.4); }
.winner-card { background: rgba(52, 211, 153, 0.05); border: 2px solid rgba(52, 211, 153, 0.5); border-radius: 12px; padding: 1.5rem; margin-bottom: 2rem; }
.variant-card { background: rgba(255,255,255,0.04); border: 1px solid rgba(167,139,250,0.2); border-radius: 12px; padding: 1rem; margin-bottom: 1rem; }
.score-badge { display: inline-block; padding: 0.25rem 0.75rem; border-radius: 9999px; font-weight: 600; font-size: 0.85rem; margin-right: 0.5rem; }
footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

render_sidebar("3_optimizer")

st.markdown("# Prompt Optimizer")
st.markdown("*Automatically generate, test, evaluate, and rank multiple prompt strategies to find the absolute best prompt for your task.*")
st.divider()

# Input Form
with st.container():
    st.markdown("### 1. Setup Your Optimization Run")

    col1, col2 = st.columns(2)
    with col1:
        task_type = st.selectbox("Task Type", ["summarization", "extraction", "classification", "question_answering", "custom"], key="auto_task")
        num_variants = st.slider("Total variants including the original", 2, 6, 3, help="More variants takes longer to run.")
        model_choice = st.selectbox("Model", ["(default)"] + get_models(), key="auto_model")
        selected_model = None if model_choice == "(default)" else model_choice

    with col2:
        initial_prompt = st.text_area("Initial Prompt", height=100, placeholder="Enter your draft prompt here...", key="auto_prompt")
        input_context = st.text_area("Input Context (Optional Data)", height=100, placeholder="Data the prompt will process (e.g. an article to summarize)...", key="auto_context")

    start_btn = st.button("Start Optimization Cycle", type="primary", use_container_width=True)

# Run Cycle
if start_btn:
    if not initial_prompt.strip():
        st.warning("Please enter an initial prompt.")
    else:
        with st.status("Running Full Optimization Cycle...", expanded=True) as status:
            st.write("Generating variants using different strategies...")
            st.write("Running experiments...")
            st.write("Evaluating outputs using LLM-as-a-judge...")
            st.write("Ranking results...")

            result = auto_optimize_full_cycle(
                task_type=task_type,
                initial_prompt=initial_prompt,
                input_context=input_context,
                model=selected_model,
                num_variants=num_variants
            )

            if result:
                st.session_state["auto_opt_result"] = result
                status.update(label="Optimization Complete!", state="complete", expanded=False)
            else:
                status.update(label="Optimization Failed", state="error", expanded=True)

# Results View
if "auto_opt_result" in st.session_state:
    data = st.session_state["auto_opt_result"]
    if data.get("failed_count"):
        st.warning(f"{data['failed_count']} variants were unavailable or failed evaluation and were excluded.")
    results = data["results"]
    best_variant_id = data["best_variant_id"]

    # Find the winning variant object
    winner = next((r for r in results if r["variant_id"] == best_variant_id), None)

    st.divider()
    st.markdown("### The Winner")

    if winner:
        st.markdown(f"""
        <div class="winner-card">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom: 1rem;">
                <h3 style="margin:0; color:#34d399;">Strategy: {winner['strategy'].title()}</h3>
                <span class="score-badge" style="background:rgba(52,211,153,0.1); color:#34d399; border:1px solid rgba(52,211,153,0.3);">
                    Score: {winner['overall_score']:.2f}/10
                </span>
            </div>
            <p><strong>AI Reasoning:</strong> {data['reasoning']}</p>
            <hr style="border-color: rgba(52,211,153,0.2);">
            <p><strong>Optimized Prompt:</strong></p>
            <pre style="background:rgba(0,0,0,0.2); padding:1rem; border-radius:8px;">{winner['prompt']}</pre>
        </div>
        """, unsafe_allow_html=True)

        if st.button("Save Winning Prompt to Library", key="save_winner", type="primary"):
            saved = save_prompt(
                title=f"Auto-Optimized ({winner['strategy']})",
                content=winner['prompt'],
                task_type=task_type,
                tags=["auto-optimized", winner['strategy']]
            )
            if saved:
                st.success("Saved to Library!")

    st.markdown("### Leaderboard")

    # Build dataframe for clean table
    df_data = []
    for r in results:
        df_data.append({
            "Rank": "1" if r["variant_id"] == best_variant_id else "—",
            "Strategy": r["strategy"].title(),
            "Score": f"{r['overall_score']:.2f}",
            "Relevance": f"{r['scores'].get('relevance', 0):.1f}",
            "Clarity": f"{r['scores'].get('clarity', 0):.1f}",
            "Latency (ms)": f"{r['latency_ms']:.0f}",
            "Tokens": r["total_tokens"]
        })
    df = pd.DataFrame(df_data)
    st.dataframe(df, use_container_width=True, hide_index=True)

    st.markdown("### Deep Dive")
    for idx, r in enumerate(results):
        with st.expander(f"{r['strategy'].title()} (Score: {r['overall_score']:.2f})", expanded=(idx==0)):
            col_p, col_o = st.columns(2)
            with col_p:
                st.markdown("**Prompt:**")
                st.code(r['prompt'], language="text")
            with col_o:
                st.markdown("**Output:**")
                st.info(r['output'])

            st.markdown("**Detailed Scores:**")
            s = r["scores"]
            c1, c2, c3, c4, c5 = st.columns(5)
            c1.metric("Relevance", f"{s.get('relevance', 0):.1f}/10")
            c2.metric("Clarity", f"{s.get('clarity', 0):.1f}/10")
            c3.metric("Format", f"{s.get('format_adherence', 0):.1f}/10")
            c4.metric("Completeness", f"{s.get('completeness', 0):.1f}/10")
            c5.metric("Hallucination Risk", f"{s.get('hallucination_risk', 0):.1f}/10")

st.divider()
if st.button("Next: Comparison →", use_container_width=True):
    st.switch_page("pages/4_comparison.py")
