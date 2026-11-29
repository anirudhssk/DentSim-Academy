"""Sign-in and registration — full-bleed clinic background with floating card."""

from __future__ import annotations

import base64
from functools import lru_cache
from pathlib import Path

import streamlit as st

from .. import db
from ..theme import esc

_BG_PATH = Path(__file__).resolve().parent.parent.parent / "assets" / "clinic_bg.jpg"


@lru_cache(maxsize=1)
def _bg_data_uri() -> str:
    if not _BG_PATH.exists():
        return ""
    encoded = base64.b64encode(_BG_PATH.read_bytes()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


def _inject_auth_styles() -> None:
    bg_uri = _bg_data_uri()
    bg_rule = (
        f"background: url('{bg_uri}') center center / cover no-repeat fixed !important;"
        if bg_uri
        else "background: linear-gradient(135deg, #eef2f7 0%, #dbe6f2 100%) !important;"
    )
    st.markdown(
        f"""
        <style>
          [data-testid="stAppViewContainer"] {{
            {bg_rule}
            min-height: 100vh;
          }}
          [data-testid="stHeader"] {{
            background: transparent !important;
          }}
          [data-testid="stAppViewContainer"] > .main .block-container {{
            max-width: 1280px !important;
            padding: 1.5rem 2.2rem 1.8rem !important;
          }}
          .ds-auth-brand {{
            display: inline-flex;
            align-items: center;
            gap: 12px;
            flex-wrap: wrap;
          }}
          .ds-auth-logo {{
            font-size: 24px;
            font-weight: 800;
            letter-spacing: -0.03em;
            color: #0f172a;
          }}
          .ds-auth-logo span {{
            color: #4f46e5;
          }}
          .ds-auth-chip {{
            display: inline-flex;
            align-items: center;
            gap: 8px;
            background: rgba(255, 255, 255, 0.92);
            backdrop-filter: blur(8px);
            border: 1px solid rgba(226, 232, 240, 0.95);
            border-radius: 999px;
            padding: 6px 14px;
            font-size: 12.5px;
            font-weight: 500;
            color: #334155;
            box-shadow: 0 4px 16px rgba(15, 23, 42, 0.08);
          }}
          .ds-auth-bottom-pill {{
            display: inline-flex;
            align-items: center;
            gap: 9px;
            background: rgba(255, 255, 255, 0.94);
            backdrop-filter: blur(8px);
            border: 1px solid rgba(226, 232, 240, 0.95);
            border-radius: 999px;
            padding: 9px 16px;
            font-size: 12.5px;
            font-weight: 500;
            color: #1e293b;
            box-shadow: 0 8px 24px rgba(15, 23, 42, 0.10);
          }}
          .ds-auth-dot {{
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: #10b981;
            flex-shrink: 0;
          }}
          .ds-auth-spacer {{
            min-height: 70vh;
          }}
          @media (max-width: 900px) {{
            .ds-auth-spacer {{ min-height: 24px; }}
          }}
          /* Floating right card */
          .st-key-auth_card {{
            background: rgba(255, 255, 255, 0.98) !important;
            backdrop-filter: blur(12px);
            border: 1px solid rgba(226, 232, 240, 0.95) !important;
            border-radius: 20px !important;
            padding: 26px 28px 22px !important;
            box-shadow: 0 24px 60px rgba(15, 23, 42, 0.16) !important;
          }}
          /* White & yellow login command buttons */
          .st-key-auth_card .stButton > button[kind="primary"],
          .st-key-auth_card .stFormSubmitButton > button {{
            background: linear-gradient(135deg, #f59e0b 0%, #eab308 100%) !important;
            border: 1px solid #d97706 !important;
            color: #ffffff !important;
            border-radius: 10px !important;
            font-weight: 700 !important;
            box-shadow: 0 6px 18px rgba(245, 158, 11, 0.30) !important;
          }}
          .st-key-auth_card .stButton > button[kind="primary"]:hover,
          .st-key-auth_card .stFormSubmitButton > button:hover {{
            background: linear-gradient(135deg, #d97706 0%, #ca8a04 100%) !important;
            border-color: #b45309 !important;
            color: #ffffff !important;
          }}
          .st-key-auth_card .stButton > button[kind="secondary"] {{
            background: #ffffff !important;
            border: 1.5px solid #f59e0b !important;
            color: #92400e !important;
            border-radius: 10px !important;
            font-weight: 600 !important;
          }}
          .st-key-auth_card .stButton > button[kind="secondary"]:hover {{
            background: #fffbeb !important;
            border-color: #d97706 !important;
            color: #78350f !important;
          }}
          /* Role selector buttons (clickable Student / Mentor) */
          .st-key-role_btn_student button,
          .st-key-role_btn_mentor button {{
            background: #f0f9ff !important;
            border: 1.5px solid #bae6fd !important;
            color: #0369a1 !important;
            border-radius: 10px !important;
            font-weight: 600 !important;
          }}
          .st-key-role_btn_student button:hover,
          .st-key-role_btn_mentor button:hover {{
            background: #e0f2fe !important;
            border-color: #38bdf8 !important;
            color: #0c4a6e !important;
          }}
          .st-key-role_btn_student button[kind="primary"],
          .st-key-role_btn_mentor button[kind="primary"] {{
            background: #bae6fd !important;
            border: 1.5px solid #0284c7 !important;
            color: #0c4a6e !important;
            font-weight: 700 !important;
            box-shadow: 0 2px 8px rgba(2, 132, 199, 0.16) !important;
          }}
          /* Password eye toggle button: light blue so icon is clearly visible */
          .st-key-auth_card [data-testid="stTextInput"] button {{
            background: #e0f2fe !important;
            background-color: #e0f2fe !important;
            color: #0369a1 !important;
            border-left: 1px solid #bae6fd !important;
            border-radius: 0 8px 8px 0 !important;
          }}
          .st-key-auth_card [data-testid="stTextInput"] button svg {{
            fill: #0369a1 !important;
            color: #0369a1 !important;
          }}
          /* Tabs underline in teal */
          .st-key-auth_card [data-baseweb="tab-highlight"] {{
            background-color: #0d9488 !important;
          }}
          .st-key-auth_card [aria-selected="true"] {{
            color: #0d9488 !important;
          }}
          .ds-or-divider {{
            display: flex;
            align-items: center;
            gap: 12px;
            margin: 14px 0 12px;
            color: #94a3b8;
            font-size: 11px;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
          }}
          .ds-or-divider::before,
          .ds-or-divider::after {{
            content: "";
            flex: 1;
            height: 1px;
            background: #e2e8f0;
          }}
          .ds-demo-foot {{
            margin-top: 12px;
            padding: 8px 10px;
            border-radius: 10px;
            background: #fffbeb;
            border: 1px solid #fde68a;
            font-size: 11.5px;
            color: #92400e;
            text-align: left;
          }}
          .ds-demo-foot code {{
            background: #ffffff;
            color: #92400e;
            border: 1px solid #fcd34d;
            padding: 2px 6px;
            border-radius: 5px;
            font-size: 11px;
          }}
        </style>
        """,
        unsafe_allow_html=True,
    )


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
    user, error = db.authenticate(email, password, role)
    if error:
        st.error(error)
    elif user:
        _finish_login(user)


def render_auth() -> None:
    _inject_auth_styles()

    left_col, right_col = st.columns([1.35, 0.9], gap="large")

    # ── Left: top brand + bottom floating feature pill ────────────────────
    with left_col:
        st.markdown(
            """
            <div class="ds-auth-brand">
              <div class="ds-auth-logo">DentSim<span>.</span></div>
              <div class="ds-auth-chip">3D Dental Procedural Lab · Random Forest Coach</div>
            </div>
            <div class="ds-auth-spacer"></div>
            <div class="ds-auth-bottom-pill">
              <span class="ds-auth-dot"></span>
              <span>4 clinical procedures · 11 live telemetry signals · Mentor review &amp; root canal gate</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # ── Right: floating white auth card ───────────────────────────────────
    with right_col:
        with st.container(border=True, key="auth_card"):
            st.markdown(
                """
                <div style="margin-bottom:14px;">
                  <div style="font-size:25px;font-weight:800;color:#0f172a;letter-spacing:-.025em;line-height:1.15;">
                    Sign in to DentSim<span style="color:#0d9488;">.</span>
                  </div>
                  <div style="font-size:13.5px;color:#64748b;margin-top:5px;">
                    Practice procedures in 3D and get instant ML coaching.
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            role = st.session_state.get("auth_role_choice", "student")
            if role not in ("student", "mentor"):
                role = "student"
            role_col_s, role_col_m = st.columns(2, gap="small")
            with role_col_s:
                if st.button(
                    "Student",
                    key="role_btn_student",
                    type="primary" if role == "student" else "secondary",
                    width="stretch",
                ):
                    st.session_state.auth_role_choice = "student"
                    st.rerun()
            with role_col_m:
                if st.button(
                    "Mentor",
                    key="role_btn_mentor",
                    type="primary" if role == "mentor" else "secondary",
                    width="stretch",
                ):
                    st.session_state.auth_role_choice = "mentor"
                    st.rerun()

            login_tab, signup_tab = st.tabs(["Sign in", "Create account"])

            # ── Sign-in tab ───────────────────────────────────────────────
            with login_tab:
                with st.form("login_form", clear_on_submit=False, border=False):
                    email = st.text_input(
                        "Email",
                        placeholder="you@example.com",
                        key=f"login_email_{role}",
                    )
                    password = st.text_input(
                        "Password",
                        type="password",
                        placeholder="Enter your password",
                        key=f"login_password_{role}",
                    )
                    submitted = st.form_submit_button(
                        "Sign in",
                        type="primary",
                        width="stretch",
                    )
                if submitted:
                    user, error = db.authenticate(email, password, role)
                    if error:
                        st.error(error)
                    elif user:
                        _finish_login(user)

                st.markdown('<div class="ds-or-divider">OR QUICK DEMO</div>', unsafe_allow_html=True)

                demo_student_col, demo_mentor_col = st.columns(2, gap="small")
                with demo_student_col:
                    if st.button("🎓  Demo student", key="demo_login_student", width="stretch"):
                        _demo_login("student", "student@dentlab.demo")
                with demo_mentor_col:
                    if st.button("🩺  Demo mentor", key="demo_login_mentor", width="stretch"):
                        _demo_login("mentor", "mentor@dentlab.demo")

                st.markdown(
                    """
                    <div class="ds-demo-foot">
                      Demo: <code>student@dentlab.demo</code> · <code>mentor@dentlab.demo</code> · <code>demo1234</code>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            # ── Create account tab ────────────────────────────────────────
            with signup_tab:
                created_student = st.session_state.get("created_student_user")
                if role == "student" and created_student:
                    st.markdown(
                        f"""
                        <div class="ds-card" style="padding:20px;border:1.5px solid #4f46e5;background:#eef2ff;margin-top:8px;">
                          <div class="ds-eyebrow" style="color:#4f46e5;">ACCOUNT CREATED</div>
                          <div style="font-size:19px;font-weight:800;color:#0f172a;margin:6px 0 4px;">
                            Welcome, {esc(created_student['name'])}!
                          </div>
                          <p style="font-size:13px;color:#475569;margin-bottom:12px;">
                            Your unique Student ID has been generated. Share it with your mentor so they can add you.
                          </p>
                          <div style="background:#ffffff;border:1.5px dashed #4f46e5;border-radius:12px;padding:12px;text-align:center;">
                            <div style="font-size:10px;letter-spacing:.14em;text-transform:uppercase;color:#64748b;font-weight:700;">
                              Your Student ID
                            </div>
                            <div style="font-size:26px;font-weight:900;color:#4f46e5;letter-spacing:.04em;margin-top:4px;">
                              {esc(created_student['student_id'])}
                            </div>
                          </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    st.markdown('<div style="height:10px;"></div>', unsafe_allow_html=True)
                    if st.button("Continue to workspace →", type="primary", width="stretch"):
                        st.session_state.pop("created_student_user", None)
                        _finish_login(created_student)
                else:
                    st.caption(
                        "Your unique Student ID will be generated automatically."
                        if role == "student"
                        else "Register and send a mentorship request to a student ID."
                    )
                    with st.form("signup_form", clear_on_submit=False, border=False):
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
                            "Create account",
                            type="primary",
                            width="stretch",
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
