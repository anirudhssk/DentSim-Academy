"""Student home: a progress-first learning workspace."""

from __future__ import annotations

import streamlit as st

from .. import db
from ..content import HAZARDS, PROCEDURES
from ..theme import esc, page_head, stat_card


def _go(page: str) -> None:
    st.session_state.page = page
    st.session_state.sim = None
    st.rerun()


def render_home(user: dict) -> None:
    attempts = db.attempts_for(user["id"])
    gate = db.gate_progress(user["id"])
    best = max((a["performance"] for a in attempts), default=0.0)
    unlocked = db.is_root_canal_unlocked(user["id"])
    passed = sum(1 for row in gate if row["passed"])
    latest = attempts[-1]["performance"] if attempts else None
    first_name = esc(user["name"].split()[0])
    next_gate = next((row for row in gate if not row["passed"]), None)
    focus_name = "Root canal treatment" if unlocked else (
        next_gate["name"] if next_gate else "Review your learning path"
    )
    focus_copy = (
        "Your foundation procedures are complete. The root canal simulation is ready when you are."
        if unlocked else
        "Build your score above 90 in each foundation procedure to unlock the next simulation."
    )

    # A clear welcome, one next step, and a compact snapshot of progress.
    st.markdown(
        f"""
        <section class="lp-welcome">
          <div>
            <div class="lp-kicker">DENTAL PROCEDURAL TRAINING · STUDENT WORKSPACE</div>
            <h1>Welcome back, {first_name}.</h1>
            <p>Build confident clinical habits through focused practice. Each simulation gives you clear feedback on technique, safety checks and the decisions that shape a better outcome.</p>
          </div>
          <div class="lp-score-tile">
            <div class="lp-score-label">Your best performance</div>
            <div class="lp-score-value">{f"{best:.0f}" if attempts else "—"}<span style="font-size:17px;color:#78919a;font-weight:600;"> / 100</span></div>
            <div class="lp-score-note">{len(attempts)} practice attempt{'s' if len(attempts) != 1 else ''} · Random Forest coaching</div>
          </div>
        </section>
        """,
        unsafe_allow_html=True,
    )

    c1, c2, c3 = st.columns([1.15, 1, 1])
    with c1:
        label = "Continue practising" if attempts else "Start your first simulation"
        if st.button(f"🧪  {label}", type="primary", use_container_width=True):
            _go("lab")
    with c2:
        if st.button("📚  Explore procedure theory", use_container_width=True):
            _go("procedures")
    with c3:
        if st.button("📊  Review my progress", use_container_width=True):
            _go("results")

    m1, m2, m3, m4 = st.columns(4, gap="medium")
    m1.markdown(stat_card("Practice attempts", len(attempts), "Across all procedures"), unsafe_allow_html=True)
    m2.markdown(stat_card("Best performance", f"{best:.0f}" if attempts else "—", "Out of 100"), unsafe_allow_html=True)
    m3.markdown(stat_card("Foundation gate", f"{passed}/3", "Procedures above 90"), unsafe_allow_html=True)
    m4.markdown(stat_card("Next milestone", "Ready" if unlocked else "In progress", "Root canal treatment"), unsafe_allow_html=True)

    # Recommended next step keeps the learning path visible on every visit.
    st.markdown(
        f"""
        <div class="lp-section-head">
          <div><div class="lp-kicker">YOUR NEXT STEP</div><h2>Keep your learning moving</h2></div>
        </div>
        <div class="lp-focus">
          <div class="lp-focus-icon">{'🌀' if unlocked else '🎯'}</div>
          <div>
            <div class="lp-kicker">{'NEW SIMULATION AVAILABLE' if unlocked else 'RECOMMENDED FOCUS'}</div>
            <h3>{esc(focus_name)}</h3>
            <p>{esc(focus_copy)}</p>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown('<div style="height:10px"></div>', unsafe_allow_html=True)
    if st.button("Open the simulation lab  →", type="primary"):
        _go("lab")

    # Four procedure cards make the course structure and unlock state scannable.
    st.markdown(
        """
        <div class="lp-section-head">
          <div><div class="lp-kicker">COURSE OVERVIEW</div><h2>Your procedure pathway</h2><p>Complete each stage with care. Your strongest attempt counts toward the unlock gate.</p></div>
          <span class="lp-ready">""" + (f"{passed}/3 foundation procedures passed" if not unlocked else "All foundation procedures passed") + """</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    procedure_ids = ("anesthesia", "extraction", "implant", "rootcanal")
    for start in (0, 2):
        cols = st.columns(2, gap="medium")
        for col, procedure_id in zip(cols, procedure_ids[start:start + 2]):
            with col:
                meta = PROCEDURES[procedure_id]
                rows = db.attempts_for(user["id"], procedure_id)
                score = max((item["performance"] for item in rows), default=0.0)
                locked = procedure_id == "rootcanal" and not unlocked
                progress = min(100, score)
                status = "Locked · pass the foundation gate" if locked else (
                    f"Best score {score:.0f}/100" if rows else "Ready to practise"
                )
                badge = '<span class="lp-locked">Unlock after 3 scores above 90</span>' if locked else (
                    '<span class="lp-ready">Ready to practise</span>'
                )
                st.markdown(
                    f"""
                    <article class="lp-procedure">
                      <div class="lp-procedure-top">
                        <div class="lp-procedure-icon">{meta['icon']}</div>
                        <div style="flex:1;min-width:0"><div class="lp-kicker">PROCEDURE {procedure_ids.index(procedure_id) + 1:02d}</div><h3>{esc(meta['name'])}</h3></div>
                        {badge}
                      </div>
                      <div class="lp-procedure-meta">{esc(meta['description'])}</div>
                      <div class="lp-score-track"><span style="width:{progress}%;"></span></div>
                      <div class="lp-procedure-meta" style="display:flex;justify-content:space-between"><span>{esc(status)}</span><span>{len(rows)} attempt{'s' if len(rows) != 1 else ''}</span></div>
                    </article>
                    """,
                    unsafe_allow_html=True,
                )
        st.markdown('<div style="height:10px"></div>', unsafe_allow_html=True)

    # Preserve the original safety education and model transparency content.
    st.markdown(
        """
        <div class="lp-note">
          <div class="lp-note-mark">🧭</div>
          <div><h3>Practice is measured, not guessed.</h3>
          <p>Eleven signals track instrument accuracy, depth, pressure, safety checks, hesitation and more. The model turns each attempt into plain-language coaching you can act on.</p></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    page_head(
        "CLINICAL SAFETY",
        "What careful practice helps prevent",
        "Small habits in the lab prepare you to make safer decisions in the clinic.",
    )
    for row_start in (0, 3):
        cols = st.columns(3, gap="medium")
        for col, hazard in zip(cols, HAZARDS[row_start:row_start + 3]):
            with col:
                tone = "red" if hazard["tone"] == "red" else ""
                st.markdown(
                    f"""
                    <div class="ds-card ds-hazard {tone}" style="min-height:190px;">
                      <span class="ds-risk {tone}">{esc(hazard['level'])} risk</span>
                      <div class="ds-icon" style="margin-top:4px;">{hazard['icon']}</div>
                      <h3 style="margin-top:10px;">{esc(hazard['title'])}</h3>
                      <p>{esc(hazard['body'])}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        st.markdown('<div style="height:12px;"></div>', unsafe_allow_html=True)

    gate_chips = []
    for row in gate:
        score_label = f"{row['best']:.0f}" if row["best"] else "Not passed"
        tone = "good" if row["passed"] else "watch"
        gate_chips.append(
            f'<span class="ds-pill {tone}" style="margin:4px 6px 0 0;">'
            f'{esc(row["name"])} · {score_label}</span>'
        )
    gate_html = "".join(gate_chips)
    st.markdown(
        f"""
        <div class="ds-card" style="display:flex;align-items:center;gap:20px;padding:22px 25px;margin-top:8px;">
          <div style="font-size:32px;">{'🔓' if unlocked else '🔒'}</div>
          <div style="flex:1">
            <div class="lp-kicker">ROOT CANAL UNLOCK GATE</div>
            <h3 style="margin:4px 0 5px;">{'Your next simulation is ready.' if unlocked else 'Root canal treatment is earned through practice.'}</h3>
            <p style="font-size:13px;color:#66808a;margin:0;">Score above 90 in anaesthesia, extraction and implant placement. Your best attempt in each procedure counts.</p>
            <div style="margin-top:8px;">{gate_html}</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
