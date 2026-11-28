"""Home page: hero banner, hazard cards, and info band."""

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
    gate     = db.gate_progress(user["id"])
    best     = max((a["performance"] for a in attempts), default=0.0)
    unlocked = db.is_root_canal_unlocked(user["id"])
    passed   = sum(1 for g in gate if g["passed"])
    latest   = attempts[-1]["performance"] if attempts else None

    # ── Hero ──────────────────────────────────────────────────────────────
    st.markdown(
        f"""
        <div class="ds-hero">
          <div>
            <div class="ds-eyebrow">DENTAL PROCEDURAL TRAINING</div>
            <h1>Small errors in practice<br/>become big errors in the clinic.</h1>
            <p>DentSim gives you a safe place to repeat injections, extractions, implant
            placement and root canal treatment — with precise feedback on depth, pressure,
            instrument choice and hesitation before you ever touch a patient.</p>
            <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:18px;">
              <span class="ds-pill">4 procedures</span>
              <span class="ds-pill">11 measured signals</span>
              <span class="ds-pill">Random Forest feedback</span>
              <span class="ds-pill {'watch' if not unlocked else 'good'}">
                {'🔒 Root canal locked' if not unlocked else '🔓 Root canal unlocked'}
              </span>
            </div>
          </div>
          <div class="ds-hero-side">
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <span style="font-size:10px;letter-spacing:.12em;text-transform:uppercase;color:#8aabb6;">
                Live model
              </span>
              <span class="ds-live">● Random Forest</span>
            </div>
            <div class="ds-hero-score">{best:.0f}<small>best performance / 100</small></div>
            <div class="ds-hero-rows">
              <div><span>Attempts logged</span><strong>{len(attempts)}</strong></div>
              <div><span>Gate procedures passed</span><strong>{passed}/3</strong></div>
              <div>
                <span>Root canal</span>
                <strong style="color:{'#10b981' if unlocked else '#f59e0b'};">
                  {'Unlocked' if unlocked else 'Locked'}
                </strong>
              </div>
              <div>
                <span>Latest attempt</span>
                <strong>{f"{latest:.0f}" if latest is not None else "—"}</strong>
              </div>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ── CTA buttons ───────────────────────────────────────────────────────
    c1, c2, c3 = st.columns([1.2, 1, 1])
    with c1:
        if st.button("🧪  Enter simulation lab", type="primary", use_container_width=True):
            _go("lab")
    with c2:
        if st.button("📚  Read procedure theory", use_container_width=True):
            _go("procedures")
    with c3:
        if st.button("📊  View your results", use_container_width=True):
            _go("results")

    st.markdown('<div style="height:36px;"></div>', unsafe_allow_html=True)

    # ── Hazard section ────────────────────────────────────────────────────
    page_head(
        "WHY THIS MATTERS",
        "Hazards of low-effort learning",
        "Watching a procedure once is not competence. These are the failures the lab is designed to catch early.",
    )

    for row_start in (0, 3):
        cols = st.columns(3, gap="medium")
        for col, hazard in zip(cols, HAZARDS[row_start: row_start + 3]):
            with col:
                tone = "red" if hazard["tone"] == "red" else ""
                st.markdown(
                    f"""
                    <div class="ds-card ds-hazard {tone}" style="min-height:180px;">
                      <span class="ds-risk {tone}">{esc(hazard['level'])} risk</span>
                      <div class="ds-icon" style="margin-top:4px;">{hazard['icon']}</div>
                      <h3 style="margin-top:10px;">{esc(hazard['title'])}</h3>
                      <p>{esc(hazard['body'])}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        st.markdown('<div style="height:14px;"></div>', unsafe_allow_html=True)

    st.markdown('<div style="height:12px;"></div>', unsafe_allow_html=True)

    # ── Info band ─────────────────────────────────────────────────────────
    st.markdown(
        """
        <div class="ds-info-band">
          <div style="flex:1;min-width:0;">
            <div class="ds-eyebrow" style="color:#2dd4bf;margin-bottom:8px;">DELIBERATE PRACTICE, MEASURED</div>
            <h3>Every attempt becomes eleven signals.</h3>
            <p>Instrument accuracy, depth deviation, over-drill events, pressure violations,
            missed checks, bleeding delay, hesitation, tool changes, warning acknowledgement,
            procedure time and high-risk attempts are scored by a Random Forest classifier and
            turned into plain-language coaching.</p>
          </div>
          <div class="ds-info-stats">
            <div style="text-align:center;">
              <strong>11</strong>
              <span>signals</span>
            </div>
            <div style="text-align:center;">
              <strong>260</strong>
              <span>trees</span>
            </div>
            <div style="text-align:center;">
              <strong>4</strong>
              <span>procedures</span>
            </div>
            <div style="text-align:center;">
              <strong style="color:#f59e0b !important;">90+</strong>
              <span>unlock gate</span>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<div style="height:28px;"></div>', unsafe_allow_html=True)

    # ── Gate explainer ────────────────────────────────────────────────────
    st.markdown(
        f"""
        <div class="ds-card" style="padding:24px 28px;display:flex;align-items:center;gap:22px;">
          <div style="font-size:36px;">{'🔓' if unlocked else '🔒'}</div>
          <div>
            <div class="ds-eyebrow">THE GATE</div>
            <h3 style="margin:4px 0 6px;">Root canal treatment is earned, not opened.</h3>
            <p style="font-size:13.5px;color:#5d7f8c;">
              Score more than 90 in anaesthesia, extraction and implant placement.
              Your best attempt in each procedure counts. The fourth simulation then
              unlocks automatically. Currently: <strong style="color:{'#10b981' if unlocked else '#f59e0b'};">
              {passed}/3 passed</strong>.
            </p>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
