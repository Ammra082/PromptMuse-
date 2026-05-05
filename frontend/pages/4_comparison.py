"""
Comparison View — run multiple prompt variants side-by-side.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import streamlit as st
from frontend.components.auth_guard import require_auth
require_auth()

from frontend.api_client import compare_prompts, get_models
from frontend.components.sidebar import render_sidebar

st.set_page_config(page_title="Comparison — PromptMuse", page_icon="", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
.stApp { background: linear-gradient(135deg, #0f0f1a 0%, #1a1a2e 50%, #16213e 100%); color: #e2e8f0; }
[data-testid="stSidebar"] { background: linear-gradient(180deg, #1e1e3f 0%, #16213e 100%); border-right: 1px solid #2d2d5e; }
.stButton > button { background: linear-gradient(135deg, #6d28d9, #4f46e5); color: white; border: none; border-radius: 8px; font-weight: 600; transition: all 0.2s; }
.stButton > button:hover { transform: translateY(-1px); box-shadow: 0 4px 15px rgba(109, 40, 217, 0.4); }
.compare-card { background: rgba(255,255,255,0.04); border: 1px solid rgba(167,139,250,0.2); border-radius: 12px; padding: 1.25rem; height: 100%; line-height: 1.7; }
.winner-card { border-color: rgba(52,211,153,0.5) !important; background: rgba(52,211,153,0.04) !important; }
footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

render_sidebar("4_comparison")

st.markdown("#  Prompt Comparison")
st.markdown("*Run 2–5 prompt variants side-by-side and compare their outputs.*")
st.divider()

# Load models for selectors
available_models = get_models()
model_options = ["(default)"] + available_models

# Global settings
col_num, col_task, col_temp, col_tok = st.columns([1, 2, 2, 2])
with col_num:
    num_variants = st.slider("Variants", 2, 5, 2, key="cmp_num", label_visibility="collapsed")
    st.caption(f"**{num_variants} variants**")
with col_task:
    task_type = st.selectbox(
        "Task Type",
        ["custom", "summarization", "rephrasing", "question_answering",
         "classification", "extraction", "brainstorming"],
        key="cmp_task",
    )
with col_temp:
    temperature = st.slider("Temperature (global)", 0.0, 2.0, 0.7, 0.05, key="cmp_temp")
with col_tok:
    max_tokens = st.slider("Max Tokens (global)", 64, 4096, 1024, 64, key="cmp_maxtok")

st.markdown("###  Prompt Variants")
st.caption("Each variant can use a different prompt text and optionally a different model.")

variants = []
for i in range(num_variants):
    with st.container():
        st.markdown(f"**Variant {i + 1}**")
        col_label, col_model, col_prompt = st.columns([1, 1.5, 4])
        with col_label:
            label = st.text_input("Label", value=f"V{i + 1}", key=f"cmp_label_{i}",
                                  label_visibility="collapsed", placeholder=f"Variant {i+1}")
        with col_model:
            model_sel = st.selectbox("Model", model_options, key=f"cmp_model_{i}",
                                     label_visibility="collapsed")
        with col_prompt:
            prompt_text = st.text_area(
                f"Prompt {i + 1}",
                height=100,
                placeholder=f"Enter variant {i + 1} prompt...",
                key=f"cmp_prompt_{i}",
                label_visibility="collapsed",
            )
        variants.append({
            "label": label or f"Variant {i + 1}",
            "prompt": prompt_text,
            "model": None if model_sel == "(default)" else model_sel,
            "temperature": temperature,
            "max_tokens": max_tokens,
        })
    st.markdown("---" if i < num_variants - 1 else "")

compare_btn = st.button(" Compare All Variants", type="primary",
                        use_container_width=True, key="cmp_run")

if compare_btn:
    filled = [v for v in variants if v["prompt"].strip()]
    if len(filled) < 2:
        st.warning(" Please enter at least 2 prompts.")
    else:
        with st.spinner(f"Running {len(filled)} variants in parallel..."):
            result = compare_prompts(filled, task_type=task_type)

        if result:
            st.session_state["cmp_result"] = result
            st.success(f" Compared {len(result['results'])} variants!")

# Results
if "cmp_result" in st.session_state:
    st.divider()
    st.markdown("###  Comparison Results")
    results = st.session_state["cmp_result"]["results"]

    # Find fastest and most token-efficient
    fastest_idx = min(range(len(results)), key=lambda i: results[i]["latency_ms"])
    least_tokens_idx = min(range(len(results)), key=lambda i: results[i]["total_tokens"])

    # Metadata overview table
    overview_data = {}
    for i, r in enumerate(results):
        badges = []
        if i == fastest_idx:
            badges.append(" Fastest")
        if i == least_tokens_idx:
            badges.append(" Cheapest")
        overview_data[r["label"]] = {
            "Model": r["model"],
            "Latency (ms)": f"{r['latency_ms']:.0f}",
            "Tokens": r["total_tokens"],
            "Badges": ", ".join(badges) if badges else "—",
        }

    try:
        import pandas as pd
        df = pd.DataFrame(overview_data).T
        st.dataframe(df, use_container_width=True)
    except Exception:
        pass

    st.markdown("<br>", unsafe_allow_html=True)

    # Side-by-side output columns
    cols = st.columns(len(results), gap="medium")
    for i, (col, r) in enumerate(zip(cols, results)):
        is_fastest = i == fastest_idx
        card_class = "winner-card" if is_fastest else "compare-card"
        with col:
            badge = " " if is_fastest else ""
            st.markdown(f"**{r['label']}{badge}**")
            st.caption(f"⏱ {r['latency_ms']:.0f}ms ·  {r['total_tokens']} tokens ·  `{r['model']}`")
            st.markdown("---")
            safe_output = r["output"].replace('<', '&lt;').replace('>', '&gt;').replace(chr(10), '<br>')
            st.markdown(
                f'<div class="{card_class}">{safe_output}</div>',
                unsafe_allow_html=True,
            )
            with st.expander("Show prompt"):
                st.code(r["prompt"], language="text")


st.divider()
if st.button("Next: Library ->", use_container_width=True):
    st.switch_page("pages/5_library.py")
