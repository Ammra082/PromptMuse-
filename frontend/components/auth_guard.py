"""
Auth Guard — Protects Streamlit pages from unauthenticated access.
"""
import streamlit as st

def require_auth():
    """
    Checks if the user is authenticated. 
    If not, redirects them to the auth page.
    Call this at the very top of every protected page.
    """
    if not st.session_state.get("authenticated", False):
        st.switch_page("pages/0_auth.py")
