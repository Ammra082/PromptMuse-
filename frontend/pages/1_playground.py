"""
Prompt Playground — test prompts with full parameter control.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import streamlit as st
from frontend.components.auth_guard import require_auth
require_auth()

from frontend.api_client import run_prompt, score_prompt, save_prompt, get_models
from frontend.components.cards import render_metadata_bar, task_type_icon
from frontend.components.sidebar import render_sidebar

st.set_page_config(page_title="Playground — PromptMuse", page_icon="", layout="wide")

# Inject shared styles
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
.stApp { background: linear-gradient(135deg, #0f0f1a 0%, #1a1a2e 50%, #16213e 100%); color: #e2e8f0; }
[data-testid="stSidebar"] { background: linear-gradient(180deg, #1e1e3f 0%, #16213e 100%); border-right: 1px solid #2d2d5e; }
.stButton > button { background: linear-gradient(135deg, #6d28d9, #4f46e5); color: white; border: none; border-radius: 8px; font-weight: 600; transition: all 0.2s; }
.stButton > button:hover { transform: translateY(-1px); box-shadow: 0 4px 15px rgba(109, 40, 217, 0.4); }
.output-box { background: rgba(255,255,255,0.04); border: 1px solid rgba(167,139,250,0.2); border-radius: 12px; padding: 1.5rem; margin-top: 1rem; line-height: 1.7; }
.score-gauge { background: rgba(255,255,255,0.04); border: 1px solid rgba(167,139,250,0.15); border-radius: 10px; padding: 1rem; text-align: center; }
footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

render_sidebar("1_playground")

st.markdown("#  Prompt Playground")
st.markdown("*Test prompts against the LLM with full parameter control.*")
st.divider()

# Load available models
with st.spinner(""):
    available_models = get_models()

# ---------------------------------------------------------------------------
# Layout: Controls (left) + Output (right)
# ---------------------------------------------------------------------------

left, right = st.columns([1, 1], gap="large")

with left:
    st.markdown("###  Your Prompt")
    prompt_text = st.text_area(
        "Enter your prompt",
        height=250,
        placeholder="Write your prompt here...\n\nExample: Summarize the key innovations of the last decade in renewable energy in 5 bullet points.",
        key="playground_prompt",
        label_visibility="collapsed",
    )

    st.markdown("###  Parameters")
    task_type = st.selectbox(
        "Task Type",
        ["custom", "summarization", "rephrasing", "question_answering",
         "classification", "extraction", "brainstorming"],
        key="playground_task_type",
    )

    model_choice = st.selectbox(
        "Model",
        ["(default)"] + available_models,
        key="pg_model",
        help="Leave as (default) to use the model set in .env",
    )
    selected_model = None if model_choice == "(default)" else model_choice

    col1, col2 = st.columns(2)
    with col1:
        temperature = st.slider("Temperature", 0.0, 2.0, 0.7, 0.05, key="pg_temp",
                                help="Higher = more creative, lower = more deterministic")
        top_p = st.slider("Top P", 0.0, 1.0, 1.0, 0.05, key="pg_topp")
    with col2:
        max_tokens = st.slider("Max Tokens", 64, 4096, 1024, 64, key="pg_maxtok")
        save_run = st.checkbox("Save this run", value=True, key="pg_save")

    run_btn = st.button(" Run Prompt", type="primary", use_container_width=True, key="pg_run")

with right:
    st.markdown("###  Output")

    if run_btn:
        if not prompt_text.strip():
            st.warning(" Please enter a prompt first.")
        else:
            with st.spinner("Running prompt..."):
                result = run_prompt(
                    prompt=prompt_text,
                    model=selected_model,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    top_p=top_p,
                    task_type=task_type,
                    save=save_run,
                )
            if result:
                st.session_state["last_result"] = result
                st.session_state.pop("last_score", None)  # Clear old score
                st.success(" Done!")

    if "last_result" in st.session_state:
        r = st.session_state["last_result"]
        render_metadata_bar({
            "model": r.get("model"),
            "latency_ms": r.get("latency_ms"),
            "total_tokens": r.get("total_tokens"),
            "temperature": r.get("temperature"),
        })
        if r.get("experiment_id"):
            st.caption(f"Experiment ID: `{r['experiment_id']}`")

        st.markdown(f"""
        <div class="output-box">
        {r['output'].replace('<', '&lt;').replace('>', '&gt;').replace(chr(10), '<br>')}
        </div>
        """, unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # Token breakdown
        with st.expander(" Token Breakdown"):
            tc1, tc2, tc3 = st.columns(3)
            tc1.metric("Prompt Tokens", r.get("prompt_tokens", 0))
            tc2.metric("Completion Tokens", r.get("completion_tokens", 0))
            tc3.metric("Total Tokens", r.get("total_tokens", 0))

        # Actions
        st.markdown("###  Actions")
        a1, a2, a3 = st.columns(3)

        with a1:
            if st.button(" Score Output", key="pg_score_btn", use_container_width=True):
                with st.spinner("Scoring..."):
                    score = score_prompt(
                        prompt=r["prompt"],
                        output=r["output"],
                        task_type=task_type,
                        experiment_id=r.get("experiment_id"),
                    )
                if score:
                    st.session_state["last_score"] = score

        with a2:
            if st.button(" Save to Library", key="pg_save_lib", use_container_width=True):
                title = prompt_text[:60] + ("..." if len(prompt_text) > 60 else "")
                saved = save_prompt(
                    title=title,
                    content=prompt_text,
                    task_type=task_type,
                )
                if saved:
                    st.success(f"Saved! ID: {saved['id']}")

        with a3:
            if st.button(" Copy Output", key="pg_copy", use_container_width=True):
                st.code(r["output"])

        # Show scores if available
        if "last_score" in st.session_state:
            sc = st.session_state["last_score"]
            st.markdown("###  Quality Scores")

            s1, s2, s3 = st.columns(3)
            s4, s5, s6 = st.columns(3)

            def _score_delta(val, invert=False):
                """Return (value, delta_str) for metric display."""
                ref = 7.0
                delta = val - ref if not invert else ref - val
                return f"{val:.1f}/10", f"{delta:+.1f}"

            with s1:
                v, d = _score_delta(sc['relevance'])
                st.metric(" Relevance", v, d)
            with s2:
                v, d = _score_delta(sc['clarity'])
                st.metric(" Clarity", v, d)
            with s3:
                v, d = _score_delta(sc['structure'])
                st.metric(" Structure", v, d)
            with s4:
                v, d = _score_delta(sc['tone_match'])
                st.metric(" Tone Match", v, d)
            with s5:
                v, d = _score_delta(sc['efficiency'])
                st.metric(" Efficiency", v, d)
            with s6:
                v, d = _score_delta(sc['hallucination_risk'], invert=True)
                st.metric(" Hall. Risk ↓", f"{sc['hallucination_risk']:.1f}/10", d)

            overall = sc['overall']
            color = "#34d399" if overall >= 7 else "#fbbf24" if overall >= 5 else "#f87171"
            st.markdown(f"""
            <div style="background:rgba(255,255,255,0.04); border:1px solid {color}40;
                        border-radius:12px; padding:1rem; margin-top:0.5rem;">
                <div style="font-size:1.5rem; font-weight:700; color:{color};">
                    Overall: {overall:.1f}/10
                </div>
                <div style="color:#94a3b8; margin-top:0.5rem; font-size:0.9rem;">
                    {sc.get('explanation', '')}
                </div>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div style="text-align:center; color:#475569; padding:4rem 2rem;">
            <div style="font-size:4rem">⌨</div>
            <p>Enter a prompt and click <strong>Run Prompt</strong> to see the output here.</p>
        </div>
        """, unsafe_allow_html=True)


st.divider()
if st.button("Next: Templates ->", use_container_width=True):
    st.switch_page("pages/2_templates.py")
