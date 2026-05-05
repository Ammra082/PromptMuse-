"""
Prompt Library & History — browse, search, find similar prompts, and manage your collection.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import streamlit as st
from frontend.components.auth_guard import require_auth
require_auth()

from frontend.api_client import get_library, get_history, get_similar_prompts, save_prompt, delete_prompt
from frontend.components.cards import task_type_icon
from frontend.components.sidebar import render_sidebar

st.set_page_config(page_title="Library — PromptMuse", page_icon="", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
.stApp { background: linear-gradient(135deg, #0f0f1a 0%, #1a1a2e 50%, #16213e 100%); color: #e2e8f0; }
[data-testid="stSidebar"] { background: linear-gradient(180deg, #1e1e3f 0%, #16213e 100%); border-right: 1px solid #2d2d5e; }
.stButton > button { background: linear-gradient(135deg, #6d28d9, #4f46e5); color: white; border: none; border-radius: 8px; font-weight: 600; transition: all 0.2s; }
.stButton > button:hover { transform: translateY(-1px); box-shadow: 0 4px 15px rgba(109, 40, 217, 0.4); }
.prompt-card { background: rgba(255,255,255,0.04); border: 1px solid rgba(167,139,250,0.15); border-radius: 10px; padding: 1rem; margin-bottom: 0.75rem; }
.similar-card { background: rgba(52, 211, 153, 0.05); border: 1px solid rgba(52, 211, 153, 0.2); border-radius: 10px; padding: 0.75rem; margin-bottom: 0.5rem; }
.del-btn > button { background: linear-gradient(135deg, #dc2626, #b91c1c) !important; }
footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

render_sidebar("5_library")

st.markdown("#  Prompt Library")
st.markdown("*Your saved prompts, searchable history, and semantic similarity search.*")
st.divider()

tab_lib, tab_hist, tab_sim, tab_add = st.tabs([" Library", " History", " Similar Search", " Add Prompt"])

# ---------------------------------------------------------------------------
# Tab: Library
# ---------------------------------------------------------------------------

with tab_lib:
    col_search, col_filter, col_refresh = st.columns([3, 1, 1])
    with col_search:
        search_query = st.text_input(" Search prompts", placeholder="Search by title or content...", key="lib_search")
    with col_filter:
        task_filter = st.selectbox("Task Type", ["All", "summarization", "rephrasing",
                                                  "question_answering", "classification",
                                                  "extraction", "brainstorming", "custom"],
                                   key="lib_task_filter")
    with col_refresh:
        st.markdown("<br>", unsafe_allow_html=True)
        refresh_lib = st.button("", key="lib_refresh", help="Refresh library")

    with st.spinner("Loading library..."):
        task_f = None if task_filter == "All" else task_filter
        library = get_library(limit=100, task_type=task_f, search=search_query or None)

    if not library:
        st.info(" Your library is empty. Save prompts from the Playground or Templates pages!")
    else:
        st.markdown(f"**{len(library)} prompt(s) found**")
        for p in library:
            icon = task_type_icon(p["task_type"])
            with st.expander(f"{icon} {p['title']} — `{p['task_type']}`", expanded=False):
                st.markdown(f"**Content:**")
                st.code(p["content"], language="text")
                if p.get("notes"):
                    st.info(f" Notes: {p['notes']}")
                if p.get("tags"):
                    tags_str = " · ".join([f"`{t}`" for t in p["tags"]])
                    st.markdown(f"**Tags:** {tags_str}")
                st.caption(f"Saved: {p['created_at'][:16]} · ID: {p['id']}")

                # Delete button
                col_spacer, col_del = st.columns([4, 1])
                with col_del:
                    if st.button(f" Delete", key=f"del_{p['id']}", help="Delete this prompt"):
                        result = delete_prompt(p["id"])
                        if result and result.get("deleted"):
                            st.success(f"Deleted prompt ID {p['id']}")
                            st.rerun()
                        else:
                            st.error("Failed to delete prompt.")

# ---------------------------------------------------------------------------
# Tab: History
# ---------------------------------------------------------------------------

with tab_hist:
    hist_task = st.selectbox("Filter by Task Type", ["All", "summarization", "rephrasing",
                                                      "question_answering", "classification",
                                                      "extraction", "brainstorming", "custom"],
                             key="hist_task_filter")
    hist_limit = st.slider("Show last N runs", 5, 100, 25, key="hist_limit")

    with st.spinner("Loading history..."):
        task_f = None if hist_task == "All" else hist_task
        history = get_history(limit=hist_limit, task_type=task_f)

    if not history:
        st.info(" No experiments yet. Run some prompts in the Playground!")
    else:
        st.markdown(f"**{len(history)} experiment(s)**")
        for exp in history:
            icon = task_type_icon(exp["task_type"])
            preview = exp["prompt_text"][:80] + ("..." if len(exp["prompt_text"]) > 80 else "")
            with st.expander(f"{icon} {preview} — `{exp['model']}`", expanded=False):
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("Model", exp["model"])
                c2.metric("Latency", f"{exp.get('latency_ms', 0) or 0:.0f}ms")
                c3.metric("Tokens", exp.get("total_tokens", 0) or 0)
                c4.metric("Temp", exp["temperature"])
                st.markdown("**Prompt:**")
                st.code(exp["prompt_text"], language="text")
                if exp.get("output"):
                    st.markdown("**Output:**")
                    st.markdown(exp["output"])
                st.caption(f"Run at: {exp['created_at'][:16]} · Exp ID: {exp['id']}")

# ---------------------------------------------------------------------------
# Tab: Similar Search
# ---------------------------------------------------------------------------

with tab_sim:
    st.markdown("###  Semantic Similarity Search")
    st.markdown("Find previously saved prompts similar to your query using FAISS vector search.")

    sim_query = st.text_area("Query prompt", height=120, placeholder="Enter a prompt to find similar ones...", key="sim_query")
    sim_k = st.slider("Top K results", 1, 10, 5, key="sim_k")

    if st.button(" Find Similar", key="sim_search", type="primary"):
        if not sim_query.strip():
            st.warning("Please enter a query.")
        else:
            with st.spinner("Searching..."):
                results = get_similar_prompts(sim_query, k=sim_k)

            if results is not None:
                total = results.get("total_indexed", 0)
                st.caption(f"Searching across **{total}** indexed prompts")
                sims = results.get("results", [])
                if not sims:
                    st.info("No similar prompts found. Save some prompts to the library first!")
                else:
                    for r in sims:
                        score = r.get("similarity_score", 0)
                        score_color = "#34d399" if score > 0.7 else "#fbbf24" if score > 0.4 else "#94a3b8"
                        with st.container():
                            st.markdown(f"""
                            <div class="similar-card">
                                <div style="display:flex; justify-content:space-between; align-items:center;">
                                    <span style="color:{score_color}; font-weight:700;">
                                        {score:.1%} match
                                    </span>
                                    <code style="font-size:0.8rem;">{r.get('task_type', 'N/A')}</code>
                                </div>
                                <div style="font-weight:600; margin: 0.4rem 0 0.2rem 0;">
                                    {r.get('title', 'Untitled')}
                                </div>
                                <small style="color:#94a3b8;">{r.get('text', '')[:220]}...</small>
                            </div>
                            """, unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Tab: Add Prompt
# ---------------------------------------------------------------------------

with tab_add:
    st.markdown("###  Save a New Prompt to Library")

    add_title = st.text_input("Title", placeholder="My Summarization Prompt", key="add_title")
    add_content = st.text_area("Prompt Content", height=200, placeholder="Enter your prompt...", key="add_content")
    add_task = st.selectbox("Task Type", ["custom", "summarization", "rephrasing",
                                           "question_answering", "classification",
                                           "extraction", "brainstorming"], key="add_task")
    add_notes = st.text_input("Notes (optional)", key="add_notes")
    add_tags_raw = st.text_input("Tags (comma-separated)", placeholder="clarity, v2, tested", key="add_tags")
    add_tags = [t.strip() for t in add_tags_raw.split(",") if t.strip()]

    if st.button(" Save to Library", type="primary", key="add_save", use_container_width=True):
        if not add_content.strip():
            st.warning("Prompt content cannot be empty.")
        else:
            saved = save_prompt(
                title=add_title or add_content[:60],
                content=add_content,
                task_type=add_task,
                notes=add_notes,
                tags=add_tags,
            )
            if saved:
                st.success(f" Saved prompt with ID {saved['id']}")
                st.balloons()


st.divider()
if st.button("Next: Dashboard ->", use_container_width=True):
    st.switch_page("pages/6_dashboard.py")
