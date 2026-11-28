"""Theory room for the four procedures."""

from __future__ import annotations

import streamlit as st

from .. import db
from ..content import PROCEDURE_THEORY
from ..theme import esc, page_head


def render_procedures(user: dict) -> None:
    unlocked = db.is_root_canal_unlocked(user["id"])

    page_head(
        "THEORY ROOM",
        "Procedure theory",
        "Read the why before you practise the how. Every simulation follows these steps in order.",
    )

    if not unlocked:
        gate    = db.gate_progress(user["id"])
        missing = [g["name"] for g in gate if not g["passed"]]
        st.info(
            "🔒 Root canal theory is visible, but the simulation stays locked until these "
            "procedures score above 90: " + ", ".join(missing) + ".",
            icon="🔐",
        )

    for index in range(0, len(PROCEDURE_THEORY), 2):
        cols = st.columns(2, gap="large")
        for col, theory in zip(cols, PROCEDURE_THEORY[index: index + 2]):
            with col:
                locked = theory["id"] == "rootcanal" and not unlocked
                with st.container(border=True):
                    st.markdown(
                        f"""
                        <div style="display:flex;align-items:center;gap:14px;margin-bottom:12px;">
                          <div style="
                            width:54px;height:54px;border-radius:14px;
                            display:grid;place-items:center;font-size:26px;
                            background:{'#fffbeb' if locked else '#e6f8f6'};
                            border:1px solid {'rgba(245,158,11,.25)' if locked else 'rgba(13,148,136,.2)'};
                            flex-shrink:0;">{theory['icon']}</div>
                          <div>
                            <div style="font-size:11px;font-weight:800;letter-spacing:.14em;
                                        text-transform:uppercase;color:{'#d97706' if locked else '#0d9488'};">
                              {esc(theory['number'])} · {esc(theory['duration'])}
                            </div>
                            <div style="font-size:17px;font-weight:700;color:#0f2b35;margin-top:2px;">
                              {esc(theory['title'])}
                            </div>
                          </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    st.caption(theory["summary"])

                    with st.expander("Read the theory", expanded=False):
                        for heading, body in theory["sections"]:
                            st.markdown(f"**{heading}**")
                            st.write(body)

                    # Key-points
                    st.markdown(
                        '<div class="ds-keypoints">'
                        + "".join(
                            f'<span style="{" background:#fffbeb;color:#d97706;border-color:rgba(245,158,11,.2);" if locked else ""}">'
                            f'{esc(point)}</span>'
                            for point in theory["key_points"]
                        )
                        + "</div>",
                        unsafe_allow_html=True,
                    )

                    if locked:
                        st.markdown(
                            '<div class="ds-locked">'
                            '🔒 Unlocks when the first three simulations each score above 90.'
                            '</div>',
                            unsafe_allow_html=True,
                        )

        st.markdown('<div style="height:10px;"></div>', unsafe_allow_html=True)
