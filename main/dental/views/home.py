"""Home page: why deliberate practice matters."""

from __future__ import annotations

import streamlit as st

from .. import db
from ..content import HAZARDS
from ..theme import esc, page_head


def _go(page: str) -> None:
    st.session_state.page = page
    st.session_state.sim = None
    st.rerun()


def render_home(user: dict) -> None:
    attempts = db.attempts_for(user["id"])
    gate = db.gate_progress(user["id"])
    best = max((a["performance"] for a in attempts), default=0.0)
    unlocked = db.is_root_canal_unlocked(user["id"])
    passed = sum(1 for g in gate if g["passed"])
    latest = attempts[-1]["performance"] if attempts else None

    st.markdown(
        f"""
        <div class="ds-hero">
          <div>
            <div class="ds-eyebrow">DENTAL PROCEDURAL TRAINING</div>
            <h1>Small errors in practice become big errors in the clinic.</h1>
            <p>DentSim gives you a safe place to repeat injections, extractions, implant placement and
            root canal treatment — with precise feedback on depth, pressure, instrument choice and
            hesitation before you ever touch a patient.</p>
            <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:16px">
              <span class="ds-pill">4 procedures</span>
              <span class="ds-pill">11 measured signals</span>
              <span class="ds-pill">Random Forest feedback</span>
            </div>
          </div>
          <div class="ds-hero-side">
            <div style="display:flex;justify-content:space-between;align-items:center">
              <span style="font-size:10px;letter-spacing:.12em;text-transform:uppercase;color:#8fb0ba">Live model</span>
              <span class="ds-live">● Random Forest</span>
            </div>
            <div class="ds-hero-score">{best:.0f}<small>best performance / 100</small></div>
            <div class="ds-hero-rows">
              <div><span>Attempts logged</span><strong>{len(attempts)}</strong></div>
              <div><span>Gate procedures passed</span><strong>{passed}/3</strong></div>
              <div><span>Root canal</span><strong style="color:{'#5fe0b0' if unlocked else '#f0bd55'}">{'Unlocked' if unlocked else 'Locked'}</strong></div>
              <div><span>Latest attempt</span><strong>{f"{latest:.0f}" if latest is not None else "—"}</strong></div>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2, c3, c4 = st.columns([1.2, 1, 1, 1])
    with c1:
        if st.button("🧪  Enter simulation lab", type="primary", use_container_width=True):
            _go("lab")
    with c2:
        if st.button("📚  Read procedure theory", use_container_width=True):
            _go("procedures")
    with c3:
        if st.button("📊  View your results", use_container_width=True):
            _go("results")
    with c4:
        st.markdown(
            f'<div style="text-align:right;font-size:11px;color:#8fb0ba;padding-top:10px">'
            f'{"🎉 Root canal unlocked" if unlocked else "🔒 Root canal locked"}</div>',
            unsafe_allow_html=True,
        )

    st.markdown('<div style="height:30px"></div>', unsafe_allow_html=True)
    page_head(
        "WHY THIS MATTERS",
        "Hazards of low-effort learning",
        "Watching a procedure once is not competence. These are the failures the lab is designed to catch early.",
    )

    for row_start in (0, 3):
        cols = st.columns(3, gap="medium")
        for col, hazard in zip(cols, HAZARDS[row_start : row_start + 3]):
            with col:
                tone = "red" if hazard["tone"] == "red" else ""
                st.markdown(
                    f"""
                    <div class="ds-card ds-hazard {tone}">
                      <span class="ds-risk {tone}">{esc(hazard['level'])} risk</span>
                      <div class="ds-icon">{hazard['icon']}</div>
                      <h3>{esc(hazard['title'])}</h3>
                      <p>{esc(hazard['body'])}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        st.markdown('<div style="height:12px"></div>', unsafe_allow_html=True)

    st.markdown('<div style="height:16px"></div>', unsafe_allow_html=True)
    st.markdown(
        """
        <div class="ds-card" style="display:grid;grid-template-columns:1.4fr .6fr;gap:30px;align-items:center;padding:28px 32px">
          <div>
            <div class="ds-eyebrow">DELIBERATE PRACTICE, MEASURED</div>
            <h2 style="font-size:24px;margin:6px 0 8px">Every attempt becomes eleven signals.</h2>
            <p style="font-size:13.5px;max-width:700px">Instrument accuracy, depth deviation, over-drill events,
            pressure violations, missed checks, bleeding delay, hesitation, tool changes, warning acknowledgement,
            procedure time and high-risk attempts are scored by a Random Forest classifier and turned into
            plain-language coaching.</p>
          </div>
          <div style="display:grid;grid-template-columns:1fr 1fr;gap:18px;text-align:center">
            <div><div style="font-size:30px;font-weight:800;color:#3dd6c4">11</div><div style="font-size:10px;color:#8fb0ba;text-transform:uppercase;letter-spacing:.08em">signals</div></div>
            <div><div style="font-size:30px;font-weight:800;color:#3dd6c4">260</div><div style="font-size:10px;color:#8fb0ba;text-transform:uppercase;letter-spacing:.08em">trees</div></div>
            <div><div style="font-size:30px;font-weight:800;color:#3dd6c4">4</div><div style="font-size:10px;color:#8fb0ba;text-transform:uppercase;letter-spacing:.08em">procedures</div></div>
            <div><div style="font-size:30px;font-weight:800;color:#3dd6c4">90+</div><div style="font-size:10px;color:#8fb0ba;text-transform:uppercase;letter-spacing:.08em">unlock gate</div></div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<div style="height:26px"></div>', unsafe_allow_html=True)
    st.markdown(
        """
        <div class="ds-card" style="padding:22px 26px">
          <div class="ds-eyebrow">THE GATE</div>
          <h3 style="margin:6px 0 4px">Root canal treatment is earned, not opened.</h3>
          <p>Score more than 90 in anaesthesia, extraction and implant placement. Your best attempt in each
          procedure counts. The fourth simulation then unlocks automatically.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
