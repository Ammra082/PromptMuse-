"""
Authentication Page
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import streamlit as st
from frontend.api_client import login_user, register_user

st.set_page_config(page_title="Auth — PromptMuse", layout="centered")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
.stApp { background: linear-gradient(135deg, #0f0f1a 0%, #1a1a2e 50%, #16213e 100%); color: #e2e8f0; }
.stButton > button { background: linear-gradient(135deg, #6d28d9, #4f46e5); color: white; border: none; border-radius: 8px; font-weight: 600; transition: all 0.2s; }
.stButton > button:hover { transform: translateY(-1px); box-shadow: 0 4px 15px rgba(109, 40, 217, 0.4); }
.stTextInput input { background: rgba(255,255,255,0.05) !important; border: 1px solid rgba(255,255,255,0.15) !important; border-radius: 8px !important; color: #e2e8f0 !important; }
footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

st.markdown("<h1 style='text-align: center; color: #a78bfa;'>PromptMuse</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center; color: #94a3b8;'>Intelligent Prompt Engineering</p>", unsafe_allow_html=True)
st.divider()

if st.session_state.get("authenticated", False):
    st.success(f"You are already logged in as **{st.session_state.get('username')}**.")
    if st.button("Go to Home"):
        st.switch_page("app.py")
    st.stop()

tab1, tab2 = st.tabs(["Login", "Register"])

with tab1:
    st.markdown("### Login")
    login_username = st.text_input("Username", key="login_username")
    login_password = st.text_input("Password", type="password", key="login_password")
    
    if st.button("Login", use_container_width=True):
        if not login_username or not login_password:
            st.error("Please fill in both fields.")
        else:
            with st.spinner("Logging in..."):
                result = login_user(login_username, login_password)
                if result and result.get("message") == "Login successful":
                    st.session_state["authenticated"] = True
                    st.session_state["username"] = result["user"]["username"]
                    st.success("Login successful!")
                    st.switch_page("app.py")
                else:
                    st.error("Invalid username or password.")

with tab2:
    st.markdown("### Create an Account")
    reg_username = st.text_input("Username", key="reg_username")
    reg_password = st.text_input("Password", type="password", key="reg_password")
    reg_confirm = st.text_input("Confirm Password", type="password", key="reg_confirm")
    
    if st.button("Register", use_container_width=True):
        if not reg_username or not reg_password:
            st.error("Please fill in all fields.")
        elif reg_password != reg_confirm:
            st.error("Passwords do not match.")
        elif len(reg_password) < 6:
            st.error("Password must be at least 6 characters.")
        else:
            with st.spinner("Registering..."):
                result = register_user(reg_username, reg_password)
                if result and result.get("message") == "Registration successful":
                    st.success("Registration successful! You can now log in.")
                else:
                    st.error("Registration failed. Username may already exist.")
