"""Sign-in and registration — clean white card auth page."""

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


def _demo_login(role: str, email: str, password: str = "demo1234") -> None:
    st.session_state[f"login_email_{role}"] = email
    st.session_state[f"login_password_{role}"] = password
    user, error = db.authenticate(email, password, role)
    if error:
        st.error(error)
    elif user:
        _finish_login(user)


def render_auth() -> None:
    # ── Layout: dark art panel left · white form card right ──────────────
    st.markdown('<div class="ds-auth-wrap">', unsafe_allow_html=True)
    art_col, form_col = st.columns([1.1, 0.9], gap="large")

    # ── Left: brand art panel ─────────────────────────────────────────────
    with art_col:
        st.markdown(
            """
            <div class="ds-auth-art">
              <div class="ds-auth-glyph">🦷</div>
              <div class="ds-eyebrow" style="margin-top:20px;color:#2dd4bf;">
                DENTAL PROCEDURAL TRAINING
              </div>
              <h1 style="color:#e8f4f6 !important;margin:14px 0 16px;">
                Practice the procedure.<br/>Protect the patient.
              </h1>
              <p style="color:#90bfc8;font-size:15px;max-width:460px;line-height:1.65;">
                A measured virtual lab for dental students — four procedures, eleven
                performance signals and a Random Forest coach that shows you exactly
                where to improve before you touch a patient.
              </p>
              <div class="ds-auth-features">
                <span>◉ &nbsp;Orbit and zoom from face to gums to a single tooth</span>
                <span>◉ &nbsp;Pick instruments from a carrier, follow the guided tip</span>
                <span>◉ &nbsp;Mentor-reviewed results and a locked root-canal gate</span>
              </div>
              <div style="margin-top:36px;display:flex;gap:28px;">
                <div>
                  <div style="font-size:28px;font-weight:800;color:#2dd4bf;">4</div>
                  <div style="font-size:10px;color:#8aabb6;text-transform:uppercase;letter-spacing:.1em;">Procedures</div>
                </div>
                <div>
                  <div style="font-size:28px;font-weight:800;color:#2dd4bf;">11</div>
                  <div style="font-size:10px;color:#8aabb6;text-transform:uppercase;letter-spacing:.1em;">Signals</div>
                </div>
                <div>
                  <div style="font-size:28px;font-weight:800;color:#f59e0b;">90+</div>
                  <div style="font-size:10px;color:#8aabb6;text-transform:uppercase;letter-spacing:.1em;">Gate score</div>
                </div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # ── Right: white form card ────────────────────────────────────────────
    with form_col:
        st.markdown('<div style="height:8px"></div>', unsafe_allow_html=True)

        # Role toggle
        role_label = st.radio(
            "I am a",
            ["Student", "Mentor"],
            horizontal=True,
            key="auth_role",
            label_visibility="collapsed",
        )
        role = role_label.lower()

        st.markdown('<div style="height:4px"></div>', unsafe_allow_html=True)

        login_tab, signup_tab = st.tabs(["Sign in", "Create account"])

        # ── Sign-in tab ───────────────────────────────────────────────────
        with login_tab:
            st.markdown(
                f"""
                <div style="margin:10px 0 18px;">
                  <div style="font-size:22px;font-weight:800;color:#0f2b35;letter-spacing:-.025em;">
                    Welcome back
                  </div>
                  <div style="font-size:13px;color:#5d7f8c;margin-top:3px;">
                    Sign in to your <strong style="color:#0d9488;">{esc(role)}</strong> account.
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            with st.form("login_form", clear_on_submit=False):
                email = st.text_input(
                    "Email address",
                    placeholder="you@example.com",
                    key=f"login_email_{role}",
                )
                password = st.text_input(
                    "Password",
                    type="password",
                    placeholder="Your password",
                    key=f"login_password_{role}",
                )
                submitted = st.form_submit_button(
                    "Sign in →",
                    type="primary",
                    use_container_width=True,
                )
            if submitted:
                user, error = db.authenticate(email, password, role)
                if error:
                    st.error(error)
                elif user:
                    _finish_login(user)

            st.markdown(
                """
                <div class="ds-demo">
                  <strong>Quick demo login</strong>
                  <span>Student · student@dentlab.demo / demo1234</span>
                  <span>Mentor &nbsp;· mentor@dentlab.demo / demo1234</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
            demo_student_col, demo_mentor_col = st.columns(2, gap="small")
            with demo_student_col:
                if st.button("Demo Student", key="demo_login_student", width="stretch"):
                    _demo_login("student", "student@dentlab.demo")
            with demo_mentor_col:
                if st.button("Demo Mentor", key="demo_login_mentor", width="stretch"):
                    _demo_login("mentor", "mentor@dentlab.demo")

        # ── Create account tab ────────────────────────────────────────────
        with signup_tab:
            created_student = st.session_state.get("created_student_user")
            if role == "student" and created_student:
                st.markdown(
                    f"""
                    <div class="ds-card" style="padding:22px;border:1.5px solid #0d9488;background:#f0fbfa;margin-top:8px;">
                      <div class="ds-eyebrow">ACCOUNT CREATED</div>
                      <div style="font-size:20px;font-weight:800;color:#0f2b35;margin:6px 0 4px;">
                        Welcome, {esc(created_student['name'])}!
                      </div>
                      <p style="font-size:13px;color:#5d7f8c;margin-bottom:14px;">
                        Your unique Student ID has been generated. Share this ID with your mentor so they can add you under their surveillance.
                      </p>
                      <div style="background:#ffffff;border:1.5px dashed #0d9488;border-radius:12px;padding:14px;text-align:center;">
                        <div style="font-size:10px;letter-spacing:.14em;text-transform:uppercase;color:#5d7f8c;font-weight:700;">
                          Your Student ID
                        </div>
                        <div style="font-size:28px;font-weight:900;color:#0d9488;letter-spacing:.04em;margin-top:4px;">
                          {esc(created_student['student_id'])}
                        </div>
                      </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                st.markdown('<div style="height:12px;"></div>', unsafe_allow_html=True)
                if st.button("Continue to workspace →", type="primary", use_container_width=True):
                    st.session_state.pop("created_student_user", None)
                    _finish_login(created_student)
            else:
                st.markdown(
                    f"""
                    <div style="margin:10px 0 18px;">
                      <div style="font-size:22px;font-weight:800;color:#0f2b35;letter-spacing:-.025em;">
                        Create your account
                      </div>
                      <div style="font-size:13px;color:#5d7f8c;margin-top:3px;">
                        {"Your unique Student ID will be generated automatically after account creation."
                         if role == "student" else
                         "Register and send a mentorship request to a student ID."}
                      </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                with st.form("signup_form", clear_on_submit=False):
                    if role == "mentor":
                        student_id = st.text_input(
                            "Student ID you mentor",
                            placeholder="STU-1001",
                            key="su_target_student",
                        )
                    else:
                        student_id = None
                    name = st.text_input(
                        "Full name", placeholder="Your name", key=f"su_name_{role}"
                    )
                    email = st.text_input(
                        "Email", placeholder="you@example.com", key=f"su_email_{role}"
                    )
                    password = st.text_input(
                        "Password",
                        type="password",
                        placeholder="At least 6 characters",
                        key=f"su_password_{role}",
                    )
                    submitted = st.form_submit_button(
                        "Create account →",
                        type="primary",
                        use_container_width=True,
                    )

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
                            _finish_login(user)
                        else:
                            st.session_state.created_student_user = user
                            st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)
    st.markdown(
        '<div style="text-align:center;color:#8aabb6;font-size:11px;padding-top:20px;">'
        "Educational prototype · not a clinical device · simulated metrics only</div>",
        unsafe_allow_html=True,
    )
