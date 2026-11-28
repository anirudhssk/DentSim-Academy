"""Shared app chrome: sidebar, top bar and notification inbox."""

from __future__ import annotations

from typing import Any

import streamlit as st

from . import db
from .theme import esc

PAGES = {
    "home":       ("🏠", "Home"),
    "procedures": ("📚", "Procedures"),
    "lab":        ("🧪", "Simulation Lab"),
    "results":    ("📊", "Results"),
}


def _avatar(name: str) -> str:
    return esc((name or "?").strip()[:1].upper())


def render_sidebar(user: dict[str, Any]) -> None:
    with st.sidebar:
        # ── Brand ─────────────────────────────────────────────────────────
        st.markdown(
            """
            <div style="display:flex;align-items:center;gap:12px;padding:4px 2px 20px;">
              <div style="
                width:46px;height:46px;border-radius:14px;
                display:grid;place-items:center;font-size:24px;
                background:linear-gradient(140deg,#2dd4bf,#0d9488);
                box-shadow:0 8px 20px rgba(13,148,136,.35);
                flex-shrink:0;">🦷</div>
              <div>
                <div style="font-weight:800;font-size:18px;letter-spacing:-.03em;line-height:1.1;color:#e8f4f6;">
                  Dent<span style="color:#2dd4bf;">Sim</span> Academy
                </div>
                <div style="font-size:9.5px;letter-spacing:.13em;text-transform:uppercase;color:#8aabb6;margin-top:3px;">
                  Procedural skills lab
                </div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # ── User chip ─────────────────────────────────────────────────────
        role_label = (
            "Mentor"
            if user["role"] == "mentor"
            else f"Student · {user.get('student_id') or ''}"
        )
        st.markdown(
            f"""
            <div style="
              display:flex;align-items:center;gap:10px;
              background:rgba(13,148,136,.12);
              border:1px solid rgba(45,212,191,.22);
              border-radius:12px;padding:10px 12px;margin-bottom:16px;">
              <div style="
                width:36px;height:36px;border-radius:50%;
                background:linear-gradient(140deg,#2dd4bf,#0d9488);
                color:#fff;display:grid;place-items:center;
                font-weight:800;font-size:15px;flex-shrink:0;">{_avatar(user['name'])}</div>
              <div style="min-width:0;">
                <div style="font-size:13px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;color:#e8f4f6;">
                  {esc(user['name'])}
                </div>
                <div style="font-size:10px;color:#8aabb6;">{esc(role_label)}</div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # ── Nav ───────────────────────────────────────────────────────────
        if user["role"] == "student":
            page_keys = ["home", "procedures", "lab", "results"]
        else:
            page_keys = ["results"]

        current = st.session_state.get(
            "page", "home" if user["role"] == "student" else "results"
        )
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

        # ── Gate progress (students only) ─────────────────────────────────
        if user["role"] == "student":
            unlocked = db.is_root_canal_unlocked(user["id"])
            gate = db.gate_progress(user["id"])
            passed = sum(1 for g in gate if g["passed"])

            gate_color = "#10b981" if unlocked else "#f59e0b"
            gate_text  = "Unlocked — ready to practise." if unlocked else "Score above 90 in each gate procedure."

            st.markdown(
                f"""
                <div style="margin-bottom:4px;">
                  <div style="font-size:10px;letter-spacing:.12em;text-transform:uppercase;color:#8aabb6;margin-bottom:6px;">
                    Root Canal Gate
                  </div>
                  <div style="font-size:22px;font-weight:800;color:{gate_color};">{passed}/3 passed</div>
                  <div style="font-size:11px;color:#8aabb6;margin-bottom:10px;">{gate_text}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            for item in gate:
                width = max(2, min(100, item["best"]))
                cls   = "pass" if item["passed"] else "fail"
                st.markdown(
                    f'<div style="font-size:10.5px;color:#8aabb6;display:flex;justify-content:space-between;margin-top:5px;">'
                    f'<span>{esc(item["name"])}</span><span>{item["best"]:.0f}</span></div>'
                    f'<div class="ds-bar" style="height:5px;"><div class="{cls}" style="width:{width}%;"></div></div>',
                    unsafe_allow_html=True,
                )

        st.markdown('<div class="ds-divider"></div>', unsafe_allow_html=True)

        # ── Model footnote ────────────────────────────────────────────────
        st.markdown(
            '<div style="font-size:10px;color:#5d7a84;line-height:1.6;">'
            'Random Forest classifier<br/>11 signals · 5 performance classes<br/>260 decision trees</div>',
            unsafe_allow_html=True,
        )

        st.markdown('<div style="height:10px;"></div>', unsafe_allow_html=True)
        if st.button("↩  Log out", key="logout", use_container_width=True):
            for key in ("user_id", "sim", "last_result", "page", "processed_runs", "mentor_student"):
                st.session_state.pop(key, None)
            st.rerun()


# ── Notifications ─────────────────────────────────────────────────────────────

def _notification_callback(request_id: int, accept: bool) -> None:
    ok, message = db.respond_request(request_id, accept)
    if ok:
        st.toast(message, icon="✅" if accept else "ℹ️")
    else:
        st.toast(message, icon="⚠️")


def render_notifications(user: dict[str, Any]) -> None:
    pending = (
        db.requests_for_student(user["id"], "pending")
        if user["role"] == "student"
        else []
    )
    unread = db.unread_notification_count(user["id"])
    count  = unread + len(pending)
    label  = f"🔔 {count}" if count else "🔔"

    with st.popover(label, use_container_width=True):
        st.markdown("#### Notifications")

        if user["role"] == "student" and pending:
            st.markdown(
                '<div class="ds-eyebrow" style="margin-bottom:8px;">Mentor requests</div>',
                unsafe_allow_html=True,
            )
            for request in pending:
                st.markdown(
                    f'<div class="ds-card" style="padding:12px;margin-bottom:8px;">'
                    f'<div style="font-size:12.5px;line-height:1.5;">'
                    f'<strong>{esc(request["mentor_name"])}</strong> wants to mentor you and review your simulation results.'
                    f'</div></div>',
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
                    '<div class="ds-eyebrow" style="margin-bottom:6px;">Waiting for acceptance</div>',
                    unsafe_allow_html=True,
                )
                for req in waiting:
                    st.caption(f"{req['student_name']} · {req['student_code']}")

        notes = db.notifications_for(user["id"], limit=10)
        st.markdown(
            '<div class="ds-eyebrow" style="margin:12px 0 6px;">Activity</div>',
            unsafe_allow_html=True,
        )
        if notes:
            for note in notes:
                dot = "🟢" if not note["read"] else "⚪"
                st.markdown(
                    f'<div style="font-size:12px;line-height:1.5;padding:7px 0;border-bottom:1px solid #dde8ed;">'
                    f'{dot} {esc(note["text"])}'
                    f'<div style="font-size:10px;color:#8aabb6;margin-top:2px;">{esc(note["created_at"][:10])}</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
        else:
            st.caption("Nothing new yet.")

        if unread:
            if st.button(
                "Mark all as read",
                key=f"mark_read_{user['id']}",
                use_container_width=True,
            ):
                db.mark_all_notifications_read(user["id"])
                st.rerun()


def render_topbar(user: dict[str, Any]) -> None:
    left, right = st.columns([9, 1.35], vertical_alignment="center")
    with left:
        role = (
            "Mentor dashboard"
            if user["role"] == "mentor"
            else f"Student workspace · {user.get('student_id', '')}"
        )
        st.markdown(
            f'<div class="ds-topline">'
            f'<strong>DentSim Academy</strong>'
            f'<span style="color:#dde8ed;">›</span>'
            f'<span>{esc(role)}</span>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with right:
        render_notifications(user)
