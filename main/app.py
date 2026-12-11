"""DentSim Academy - Streamlit entry point.

Run with:
    streamlit run app.py
"""
#new

from __future__ import annotations

import streamlit as st

from dental import db, ui
from dental.learning_ui import inject_learning_ui
from dental.ml import predict_performance
from dental.theme import inject_theme
from dental.views import auth, home, lab, procedures, results

st.set_page_config(
    page_title="DentSim Academy · Dental Procedure Lab",
    page_icon="🦷",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_theme()
inject_learning_ui()

try:
    db.ensure_seeded(predict_performance)
except Exception as exc:  # pragma: no cover - startup safety
    st.error("The app could not initialise its database or model.")
    with st.expander("Technical details"):
        st.exception(exc)
    st.stop()

user_id = st.session_state.get("user_id")
user = db.get_user(user_id) if user_id else None

if not user:
    for key in ("user_id", "sim", "last_result", "page"):
        st.session_state.pop(key, None)
    auth.render_auth()
    st.stop()

# Mentors only ever see the results dashboard.
if user["role"] == "mentor":
    page = "results"
    st.session_state.page = "results"
else:
    page = st.session_state.get("page", "home")
    if page not in ("home", "procedures", "lab", "results"):
        page = "home"
        st.session_state.page = page

ui.render_sidebar(user)
ui.render_topbar(user)

try:
    if page == "home":
        home.render_home(user)
    elif page == "procedures":
        procedures.render_procedures(user)
    elif page == "lab":
        if user["role"] != "student":
            st.warning("The simulation lab is available to students only.")
            results.render_results(user)
        else:
            lab.render_lab(user)
    else:
        results.render_results(user)
except Exception as exc:  # pragma: no cover - keep the shell usable
    st.error("Something went wrong while rendering this page.")
    with st.expander("Technical details"):
        st.exception(exc)
