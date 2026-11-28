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
        gate = db.gate_progress(user["id"])
        missing = [g["name"] for g in gate if not g["passed"]]
        st.info(
            "🔒 Root canal theory is visible, but the simulation stays locked until these procedures score above 90: "
            + ", ".join(missing)
            + ".",
            icon="🔐",
        )

    for index in range(0, len(PROCEDURE_THEORY), 2):
        cols = st.columns(2, gap="large")
        for col, theory in zip(cols, PROCEDURE_THEORY[index : index + 2]):
            with col:
                with st.container(border=True):
                    locked = theory["id"] == "rootcanal" and not unlocked
                    st.markdown(
                        f'<div class="ds-num" style="color:#3dd6c4;font-weight:800;font-size:12px;letter-spacing:.16em">'
                        f'{esc(theory["number"])} · {esc(theory["duration"])}</div>'
                        f'<div style="font-size:28px;margin-top:6px">{theory["icon"]}</div>',
                        unsafe_allow_html=True,
                    )
                    st.markdown(f"### {theory['title']}")
                    st.caption(theory["summary"])

                    with st.expander("Read the theory", expanded=False):
                        for heading, body in theory["sections"]:
                            st.markdown(f"**{heading}**")
                            st.write(body)

                    st.markdown(
                        '<div class="ds-keypoints">'
                        + "".join(f"<span>{esc(point)}</span>" for point in theory["key_points"])
                        + "</div>",
                        unsafe_allow_html=True,
                    )
                    if locked:
                        st.markdown(
                            '<div class="ds-locked">🔒 Unlocks when the first three simulations each score above 90.</div>',
                            unsafe_allow_html=True,
                        )
        st.markdown('<div style="height:8px"></div>', unsafe_allow_html=True)
