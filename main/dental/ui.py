"""Shared app chrome: sidebar, top bar and notification inbox."""

from __future__ import annotations

from typing import Any

import streamlit as st

from . import db
from .theme import esc

PAGES = {
    "home": ("🏠", "Home"),
    "procedures": ("📚", "Procedures"),
    "lab": ("🧪", "Simulation lab"),
    "results": ("📊", "Results"),
}


def _avatar(name: str) -> str:
    return esc((name or "?").strip()[:1].upper())


def render_sidebar(user: dict[str, Any]) -> None:
    with st.sidebar:
        st.markdown(
            f"""
            <div style="display:flex;align-items:center;gap:11px;padding:6px 2px 16px">
              <div style="width:44px;height:44px;border-radius:13px;display:grid;place-items:center;
                          font-size:23px;background:linear-gradient(140deg,#1fc0b4,#0c6f78);
                          box-shadow:0 10px 24px rgba(31,192,180,.25)">🦷</div>
              <div>
                <div style="font-weight:800;font-size:18px;letter-spacing:-.03em;line-height:1.1">
                  Dent<span style="color:#3dd6c4">Sim</span> Academy
                </div>
                <div style="font-size:9.5px;letter-spacing:.13em;text-transform:uppercase;color:#8fb0ba;margin-top:2px">
                  Procedural skills lab
                </div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        role_label = "Mentor" if user["role"] == "mentor" else f"Student · {user.get('student_id') or ''}"
        st.markdown(
            f"""
            <div style="display:flex;align-items:center;gap:10px;background:rgba(61,214,196,.06);
                        border:1px solid rgba(112,190,200,.18);border-radius:13px;padding:10px 11px;margin-bottom:14px">
              <div style="width:34px;height:34px;border-radius:50%;background:#3dd6c4;color:#06333a;
                          display:grid;place-items:center;font-weight:800">{_avatar(user['name'])}</div>
              <div style="min-width:0">
                <div style="font-size:13px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{esc(user['name'])}</div>
                <div style="font-size:10px;color:#8fb0ba">{esc(role_label)}</div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if user["role"] == "student":
            page_keys = ["home", "procedures", "lab", "results"]
        else:
            page_keys = ["results"]

        current = st.session_state.get("page", "home" if user["role"] == "student" else "results")
        for key in page_keys:
            icon, label = PAGES[key]
            if st.button(
                f"{icon}  {label}",
                key=f"nav_{key}",
                use_container_width=True,
                type="primary" if current == key else "secondary",
            ):
                st.session_state.page = key
                st.session_state.sim = None
                st.rerun()

        st.markdown('<div class="ds-divider"></div>', unsafe_allow_html=True)

        if user["role"] == "student":
            unlocked = db.is_root_canal_unlocked(user["id"])
            gate = db.gate_progress(user["id"])
            passed = sum(1 for g in gate if g["passed"])
            st.markdown(
                f"""
                <div style="font-size:10px;letter-spacing:.13em;text-transform:uppercase;color:#8fb0ba;margin-bottom:6px">
                  Root canal gate
                </div>
                <div style="font-size:22px;font-weight:800;color:{'#5fe0b0' if unlocked else '#f0bd55'}">
                  {passed}/3 passed
                </div>
                <div style="font-size:11px;color:#8fb0ba;margin-bottom:8px">
                  {'Unlocked — ready to practise.' if unlocked else 'Score above 90 in each gate procedure.'}
                </div>
                """,
                unsafe_allow_html=True,
            )
            for item in gate:
                width = max(2, min(100, item["best"]))
                cls = "pass" if item["passed"] else "fail"
                st.markdown(
                    f'<div style="font-size:10.5px;color:#8fb0ba;display:flex;justify-content:space-between;margin-top:6px">'
                    f'<span>{esc(item["name"])}</span><span>{item["best"]:.0f}</span></div>'
                    f'<div class="ds-bar" style="height:6px"><div class="{cls}" style="width:{width}%"></div></div>',
                    unsafe_allow_html=True,
                )

        st.markdown('<div class="ds-divider"></div>', unsafe_allow_html=True)
        st.markdown(
            '<div style="font-size:10px;color:#6f929c;line-height:1.6">'
            'Random Forest classifier<br/>11 signals · 5 performance classes<br/>260 decision trees</div>',
            unsafe_allow_html=True,
        )
        if st.button("↩  Log out", key="logout", use_container_width=True):
            for key in ("user_id", "sim", "last_result", "page", "processed_runs", "mentor_student"):
                st.session_state.pop(key, None)
            st.rerun()


def _notification_callback(request_id: int, accept: bool) -> None:
    ok, message = db.respond_request(request_id, accept)
    if ok:
        st.toast(message, icon="✅" if accept else "ℹ️")
    else:
        st.toast(message, icon="⚠️")


def render_notifications(user: dict[str, Any]) -> None:
    pending = db.requests_for_student(user["id"], "pending") if user["role"] == "student" else []
    unread = db.unread_notification_count(user["id"])
    count = unread + len(pending)
    label = f"🔔 {count}" if count else "🔔"

    with st.popover(label, use_container_width=True):
        st.markdown("#### Notifications")
        if user["role"] == "student" and pending:
            st.markdown(
                '<div class="ds-eyebrow" style="margin-bottom:6px">Mentor requests</div>',
                unsafe_allow_html=True,
            )
            for request in pending:
                st.markdown(
                    f'<div class="ds-card" style="padding:12px;margin-bottom:8px">'
                    f'<div style="font-size:12.5px;line-height:1.45"><strong>{esc(request["mentor_name"])}</strong> '
                    f'wants to mentor you and review your simulation results.</div></div>',
                    unsafe_allow_html=True,
                )
                c1, c2 = st.columns(2)
                c1.button(
                    "Accept",
                    key=f"accept_req_{request['id']}",
                    type="primary",
                    use_container_width=True,
                    on_click=_notification_callback,
                    args=(request["id"], True),
                )
                c2.button(
                    "Decline",
                    key=f"decline_req_{request['id']}",
                    use_container_width=True,
                    on_click=_notification_callback,
                    args=(request["id"], False),
                )

        if user["role"] == "mentor":
            waiting = db.requests_sent_by(user["id"], "pending")
            if waiting:
                st.markdown(
                    '<div class="ds-eyebrow" style="margin-bottom:6px">Waiting for acceptance</div>',
                    unsafe_allow_html=True,
                )
                for request in waiting:
                    st.caption(f"{request['student_name']} · {request['student_code']}")

        notes = db.notifications_for(user["id"], limit=10)
        st.markdown(
            '<div class="ds-eyebrow" style="margin:10px 0 6px">Activity</div>',
            unsafe_allow_html=True,
        )
        if notes:
            for note in notes:
                dot = "🟢" if not note["read"] else "⚪"
                st.markdown(
                    f'<div style="font-size:12px;line-height:1.45;padding:7px 0;border-bottom:1px solid rgba(112,190,200,.12)">'
                    f'{dot} {esc(note["text"])}'
                    f'<div style="font-size:10px;color:#8fb0ba;margin-top:2px">{esc(note["created_at"][:10])}</div></div>',
                    unsafe_allow_html=True,
                )
        else:
            st.caption("Nothing new yet.")

        if unread:
            if st.button("Mark all as read", key=f"mark_read_{user['id']}", use_container_width=True):
                db.mark_all_notifications_read(user["id"])
                st.rerun()


def render_topbar(user: dict[str, Any]) -> None:
    left, right = st.columns([9, 1.35], vertical_alignment="center")
    with left:
        role = "Mentor dashboard" if user["role"] == "mentor" else f"Student workspace · {user.get('student_id', '')}"
        st.markdown(
            f'<div class="ds-topline"><strong>DentSim Academy</strong><span>›</span><span>{esc(role)}</span></div>',
            unsafe_allow_html=True,
        )
    with right:
        render_notifications(user)
