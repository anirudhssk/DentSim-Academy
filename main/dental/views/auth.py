"""Sign-in and registration."""

from __future__ import annotations

import streamlit as st

from .. import db
from ..theme import esc


def _finish_login(user: dict) -> None:
    st.session_state.user_id = user["id"]
    st.session_state.page = "home" if user["role"] == "student" else "results"
    st.session_state.sim = None
    st.session_state.last_result = None
    st.session_state.processed_runs = set()
    st.session_state.mentor_student = None
    st.toast(f"Signed in as {user['name']}", icon="✅")
    st.rerun()


def render_auth() -> None:
    st.markdown('<div class="ds-auth-wrap">', unsafe_allow_html=True)
    art, form_side = st.columns([1.05, 0.95], gap="large")

    with art:
        st.markdown(
            """
            <div class="ds-auth-art">
              <div class="ds-auth-glyph">🦷</div>
              <div class="ds-eyebrow" style="margin-top:18px">DENTAL PROCEDURAL TRAINING</div>
              <h1>Practice the the procedure.<br/>Protect the patient.</h1>
              <p>A measured virtual lab for dental students — four procedures, eleven performance signals
              and a Random Forest coach that shows you exactly where to improve before you touch a patient.</p>
              <div class="ds-auth-features">
                <span>◉ Orbit and zoom from the face to the gums to a single tooth</span>
                <span>◉ Pick instruments from a carrier and follow the pointer-guided tip</span>
                <span>◉ Mentor-reviewed results and a locked root-canal gate</span>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with form_side:
        st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)
        role_label = st.radio(
            "I am a",
            ["Student", "Mentor"],
            horizontal=True,
            key="auth_role",
            label_visibility="collapsed",
        )
        role = role_label.lower()

        login_tab, signup_tab = st.tabs(["Sign in", "Create account"])

        with login_tab:
            st.markdown("### Welcome back")
            st.caption(f"Sign in to your {role} account.")
            with st.form("login_form", clear_on_submit=False):
                email = st.text_input("Email", placeholder="you@example.com", key=f"login_email_{role}")
                password = st.text_input("Password", type="password", key=f"login_password_{role}")
                submitted = st.form_submit_button("Sign in", type="primary", use_container_width=True)
            if submitted:
                user, error = db.authenticate(email, password, role)
                if error:
                    st.error(error)
                elif user:
                    _finish_login(user)

            st.markdown(
                """
                <div class="ds-demo">
                  <strong>Demo accounts</strong>
                  <span>Student: student@dentlab.demo / demo1234</span>
                  <span>Mentor: mentor@dentlab.demo / demo1234</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with signup_tab:
            st.markdown("### Create your account")
            if role == "student":
                st.caption("Register with the student ID your mentor will use to find you.")
            else:
                st.caption("Register and send a mentorship request to a student ID.")

            with st.form("signup_form", clear_on_submit=False):
                if role == "student":
                    student_id = st.text_input("Student ID", placeholder="STU-1003", key="su_student_id")
                else:
                    student_id = st.text_input(
                        "Student ID you mentor", placeholder="STU-1001", key="su_target_student"
                    )
                name = st.text_input("Full name", placeholder="Your name", key=f"su_name_{role}")
                email = st.text_input("Email", placeholder="you@example.com", key=f"su_email_{role}")
                password = st.text_input(
                    "Password", type="password", placeholder="At least 6 characters", key=f"su_password_{role}"
                )
                submitted = st.form_submit_button("Create account", type="primary", use_container_width=True)

            if submitted:
                user, error = db.create_user(
                    role=role,
                    name=name,
                    email=email,
                    password=password,
                    student_id=student_id,
                )
                if error:
                    st.error(error)
                elif user:
                    if role == "mentor":
                        ok, message = db.create_mentor_request(user["id"], student_id)
                        if ok:
                            st.success(f"Account created. {message}")
                        else:
                            db.notify(
                                user["id"],
                                f"No student with ID {student_id.strip().upper()} was found. Use Add student once they register.",
                                "info",
                            )
                            st.info(f"Account created. {message} You can use Add student later.")
                    else:
                        st.success("Account created. Signing you in…")
                    _finish_login(user)

    st.markdown("</div>", unsafe_allow_html=True)
    st.markdown(
        '<div style="text-align:center;color:#6f929c;font-size:11px;padding-top:18px">'
        "Educational prototype · not a clinical device · simulated metrics only</div>",
        unsafe_allow_html=True,
    )
