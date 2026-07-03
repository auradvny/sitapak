# Dashboard.py

import streamlit as st

if not st.session_state.get("logged_in", False):
    st.warning("Silakan login terlebih dahulu")
    st.stop()

st.title("Dashboard")