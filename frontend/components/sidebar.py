"""
Shared sidebar component for all PromptMuse pages.
Call render_sidebar() at the top of each page inside `with st.sidebar:`.
"""
import streamlit as st
from typing import Optional


PAGES = [
    ("Home", "app.py"),
    ("Playground", "pages/1_playground.py"),
    ("Templates", "pages/2_templates.py"),
    ("Optimizer", "pages/3_optimizer.py"),
    ("Comparison", "pages/4_comparison.py"),
    ("Library", "pages/5_library.py"),
    ("Dashboard", "pages/6_dashboard.py"),
]


def render_sidebar(active_page: Optional[str] = None):
    """Render the shared PromptMuse sidebar with backend status."""
    with st.sidebar:
        # Logo / branding
        st.markdown("""
        <div style="text-align:center; padding: 0.5rem 0 1rem 0;">
            <div style="font-size: 1.6rem; font-weight: 800;
                        background: linear-gradient(135deg, #a78bfa, #60a5fa);
                        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
                        background-clip: text;">
                PromptMuse
            </div>
            <div style="font-size: 0.75rem; color: #64748b;">
                Intelligent Prompt Engineering
            </div>
        </div>
        """, unsafe_allow_html=True)

        st.divider()

        # Backend status
        _render_backend_status()

        st.divider()

        # Navigation hint
        st.markdown("<div style='color:#64748b; font-size:0.8rem; margin-bottom:0.5rem;'>NAVIGATION</div>",
                    unsafe_allow_html=True)
        
        # Inject custom styling to make page_link look like the rest of our UI without default Streamlit borders
        st.markdown("""
        <style>
        [data-testid="stPageLink-NavLink"] {
            padding: 0.2rem 0.5rem;
            border-radius: 6px;
        }
        [data-testid="stPageLink-NavLink"]:hover {
            background-color: rgba(167, 139, 250, 0.1);
        }
        </style>
        """, unsafe_allow_html=True)

        for label, path in PAGES:
            # We match active page by checking if the active_page (e.g. "1_playground") is in the path
            is_active = active_page and active_page in path
            prefix = "▶ " if is_active else "   "
            st.page_link(path, label=f"{prefix}{label}")

        st.divider()
        st.caption("v2.0.0 · FastAPI + Streamlit")

        if st.session_state.get("authenticated", False):
            if st.button("Logout", use_container_width=True):
                st.session_state.clear()
                st.switch_page("pages/0_auth.py")


def _render_backend_status():
    """Check and render the backend health status."""
    try:
        import httpx
        r = httpx.get("http://localhost:8000/health", timeout=3.0)
        if r.status_code == 200:
            data = r.json()
            st.markdown("""
            <div style="background:rgba(52,211,153,0.1); border:1px solid rgba(52,211,153,0.3);
                        border-radius:8px; padding:0.75rem; margin-bottom:0.5rem;">
                <div style="color:#34d399; font-size:0.85rem; font-weight:600;"> Backend Online</div>
            </div>
            """, unsafe_allow_html=True)
            provider = data.get("llm_provider", "groq").upper()
            model = data.get("groq_model", "unknown")
            st.caption(f"Provider: **{provider}**")
            st.caption(f"Model: `{model}`")
        else:
            _render_backend_offline()
    except Exception:
        _render_backend_offline()


def _render_backend_offline():
    st.markdown("""
    <div style="background:rgba(239,68,68,0.1); border:1px solid rgba(239,68,68,0.3);
                border-radius:8px; padding:0.75rem; margin-bottom:0.5rem;">
        <div style="color:#f87171; font-size:0.85rem; font-weight:600;"> Backend Offline</div>
        <div style="color:#94a3b8; font-size:0.75rem; margin-top:0.25rem;">
            Run: uvicorn backend.main:app --reload
        </div>
    </div>
    """, unsafe_allow_html=True)
