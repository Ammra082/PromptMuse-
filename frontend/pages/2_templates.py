"""
Templates Page — browse and fill predefined prompt templates.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import streamlit as st
from frontend.components.auth_guard import require_auth
require_auth()

from frontend.api_client import get_templates, run_prompt
from frontend.components.cards import task_type_icon
from frontend.components.sidebar import render_sidebar

st.set_page_config(page_title="Templates — PromptMuse", page_icon="", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
.stApp { background: linear-gradient(135deg, #0f0f1a 0%, #1a1a2e 50%, #16213e 100%); color: #e2e8f0; }
[data-testid="stSidebar"] { background: linear-gradient(180deg, #1e1e3f 0%, #16213e 100%); border-right: 1px solid #2d2d5e; }
.stButton > button { background: linear-gradient(135deg, #6d28d9, #4f46e5); color: white; border: none; border-radius: 8px; font-weight: 600; }
.stButton > button:hover { transform: translateY(-1px); box-shadow: 0 4px 15px rgba(109, 40, 217, 0.4); }
.template-card { background: rgba(255,255,255,0.04); border: 1px solid rgba(167,139,250,0.2); border-radius: 12px; padding: 1.25rem; margin-bottom: 1rem; cursor: pointer; transition: all 0.2s; }
.template-card:hover { border-color: rgba(167,139,250,0.5); }
footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

render_sidebar("2_templates")

st.markdown("#  Prompt Templates")
st.markdown("*Select a template, fill in the fields, and run it instantly.*")
st.divider()

def _default_placeholder(field: str) -> str:
    defaults = {
        "role": "helpful assistant",
        "tone": "professional",
        "audience": "general audience",
        "format": "prose / bullet points / JSON",
        "constraints": "none",
        "max_bullets": "5",
        "count": "5",
        "categories": "Technology, Science, Health, Business, Entertainment",
        "fields_to_extract": "name, date, location",
        "entity_types": "people, places, organizations",
    }
    return defaults.get(field, f"Enter {field}...")


TASK_TYPES = ["All", "summarization", "rephrasing", "question_answering",
              "classification", "extraction", "brainstorming"]

selected_type = st.selectbox("Filter by task type:", TASK_TYPES, key="tmpl_filter")

with st.spinner("Loading templates..."):
    if selected_type == "All":
        templates = get_templates()
    else:
        templates = get_templates(selected_type)

if not templates:
    st.info("No templates found. Make sure the backend is running.")
    st.stop()

st.markdown(f"**{len(templates)} template(s) found**")
st.markdown("<br>", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Template selection
# ---------------------------------------------------------------------------

template_names = [f"{task_type_icon(t['task_type'])} {t['name']}" for t in templates]
chosen_idx = st.selectbox("Choose a template:", range(len(templates)),
                          format_func=lambda i: template_names[i], key="tmpl_choice")

chosen = templates[chosen_idx]

col_info, col_fill = st.columns([1, 1], gap="large")

with col_info:
    st.markdown(f"### {task_type_icon(chosen['task_type'])} {chosen['name']}")
    st.caption(f"Task: **{chosen['task_type']}**")
    st.markdown(chosen.get("description", ""))

    st.markdown("**Template:**")
    st.code(chosen["template_text"], language="text")

with col_fill:
    st.markdown("###  Fill in the fields")

    # Identify placeholders in template
    import re
    placeholders = re.findall(r"\{(\w+)\}", chosen["template_text"])
    unique_placeholders = list(dict.fromkeys(placeholders))  # preserve order, deduplicate

    field_values = {}
    for ph in unique_placeholders:
        label = ph.replace("_", " ").title()
        is_long = ph in ("text", "context", "topic", "problem", "question")
        if is_long:
            field_values[ph] = st.text_area(f"**{label}**", key=f"tmpl_field_{ph}", height=120)
        else:
            field_values[ph] = st.text_input(f"**{label}**", key=f"tmpl_field_{ph}",
                                              placeholder=_default_placeholder(ph))

    # Parameters
    with st.expander(" Advanced Parameters"):
        temperature = st.slider("Temperature", 0.0, 2.0, 0.7, 0.05, key="tmpl_temp")
        max_tokens = st.slider("Max Tokens", 64, 4096, 1024, 64, key="tmpl_maxtok")

    if st.button(" Run Template", type="primary", use_container_width=True, key="tmpl_run"):
        # Build filled prompt
        try:
            filled = chosen["template_text"].format(**field_values)
        except KeyError as e:
            st.error(f"Missing field: {e}")
            st.stop()

        st.markdown("**Filled Prompt:**")
        st.code(filled, language="text")

        with st.spinner("Running..."):
            result = run_prompt(
                prompt=filled,
                temperature=temperature,
                max_tokens=max_tokens,
                task_type=chosen["task_type"],
            )
        if result:
            st.markdown("###  Output")
            st.success(" Done!")
            st.markdown(result["output"])
            st.caption(
                f"Model: `{result['model']}` · "
                f"Latency: {result.get('latency_ms', 0):.0f}ms · "
                f"Tokens: {result.get('total_tokens', 0)}"
            )



st.divider()
if st.button("Next: Optimizer ->", use_container_width=True):
    st.switch_page("pages/3_optimizer.py")
