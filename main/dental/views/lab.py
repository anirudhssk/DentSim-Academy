"""Simulation lab: choose a procedure and run the 3D component."""

from __future__ import annotations

import uuid
from typing import Any

import streamlit as st

from .. import db
from ..content import LAB_CONTROLS, PROCEDURES
from ..ml import predict_performance
from ..sim import dental_simulator
from ..theme import band_colour, esc, page_head, pill, progress_row, ring, weakness_card

PROCEDURE_ORDER = ["anesthesia", "extraction", "implant", "rootcanal"]


def _start(procedure_id: str) -> None:
    st.session_state.sim = {"procedure": procedure_id, "run_id": uuid.uuid4().hex}
    st.session_state.last_result = None
    st.rerun()


def _close_sim() -> None:
    st.session_state.sim = None
    st.rerun()


def _goto(page: str) -> None:
    st.session_state.page = page
    st.session_state.sim = None
    st.rerun()


def render_lab(user: dict) -> None:
    sim = st.session_state.get("sim")
    if sim:
        _render_simulation(user, sim)
        return

    result = st.session_state.get("last_result")
    if result:
        _render_result(user, result)

    _render_lab_cards(user)


def _render_simulation(user: dict, sim: dict[str, Any]) -> None:
    procedure_id = sim["procedure"]
    run_id       = sim["run_id"]
    meta         = PROCEDURES[procedure_id]

    head, action = st.columns([6, 1], vertical_alignment="center")
    with head:
        page_head(
            "SIMULATION IN PROGRESS",
            meta["name"],
            "Drag to rotate · scroll to zoom · take a tool from the carrier · follow the green target.",
        )
    with action:
        if st.button("✕  Exit", use_container_width=True):
            _close_sim()

    value = dental_simulator(
        procedure_id=procedure_id,
        run_id=run_id,
        student_name=user["name"],
        key=f"dental_sim_{run_id}",
    )

    if not value or value.get("run_id") != run_id:
        return
    if value.get("type") == "exit":
        _close_sim()
        return
    if value.get("type") == "error":
        st.error(f"The 3D lab could not start: {value.get('message', 'unknown error')}")
        if st.button("Back to lab"):
            _close_sim()
        return
    if value.get("type") != "complete":
        return

    processed = st.session_state.setdefault("processed_runs", set())
    if run_id in processed:
        return
    processed.add(run_id)

    features   = value.get("features") or {}
    prediction = predict_performance(features)
    was_unlocked = db.is_root_canal_unlocked(user["id"])
    attempt_id = db.add_attempt(
        user_id=user["id"],
        procedure_id=procedure_id,
        features=features,
        performance=prediction["performance"],
        band=prediction["band"],
        probabilities=prediction["probabilities"],
        feedback=prediction["feedback"],
        steps=value.get("steps") or [],
    )
    now_unlocked = db.is_root_canal_unlocked(user["id"])
    if now_unlocked and not was_unlocked:
        db.notify(
            user["id"],
            "Root canal simulation unlocked — all three gate procedures scored above 90.",
            "success",
        )

    st.session_state.last_result = {
        "attempt_id":    attempt_id,
        "procedure":     procedure_id,
        "features":      features,
        "prediction":    prediction,
        "unlocked_now":  now_unlocked and not was_unlocked,
    }
    st.session_state.sim = None
    st.rerun()


def _render_result(user: dict, result: dict[str, Any]) -> None:
    procedure_id = result["procedure"]
    prediction   = result["prediction"]
    features     = result["features"]
    score        = float(prediction["performance"])
    meta         = PROCEDURES[procedure_id]
    confidence   = float(prediction.get("confidence", 0)) * 100

    # ── Score card ────────────────────────────────────────────────────────
    st.markdown(
        f"""
        <div class="ds-card" style="padding:26px 28px;margin-bottom:18px;">
          <div style="display:flex;gap:26px;align-items:center;flex-wrap:wrap;">
            {ring(score, "performance", band_colour(score))}
            <div style="flex:1;min-width:260px;">
              <div class="ds-eyebrow">ATTEMPT COMPLETE · {esc(meta['name'])}</div>
              <h2 style="margin:6px 0 6px;font-size:34px;">{score:.1f} / 100</h2>
              <div class="ds-inline">
                {pill(prediction['band'], 'good' if score >= 80 else 'watch' if score >= 60 else 'critical')}
                {pill(f"Random Forest confidence {confidence:.0f}%", 'muted')}
              </div>
              <p style="margin-top:10px;font-size:13px;color:#5d7f8c;">
                The classifier scored the eleven signals from this attempt.
                {'Root canal treatment is now unlocked.' if result.get('unlocked_now') else
                 'Review the weakest signals below, then try again.'}
              </p>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if result.get("unlocked_now"):
        st.success(
            "🎉 Root canal treatment unlocked — all three gate procedures are now above 90.",
            icon="🔓",
        )

    weaknesses = [item for item in prediction.get("feedback", []) if item.get("health", 100) < 80][:3]
    left, right = st.columns([1.35, 1], gap="large")

    with left:
        with st.container(border=True):
            st.markdown("#### Where to focus next")
            if weaknesses:
                for item in weaknesses:
                    st.markdown(weakness_card(item), unsafe_allow_html=True)
            else:
                st.success("✓ No weak signals detected. Excellent work.", icon="✅")

            with st.expander("See all eleven signals"):
                rows = "".join(
                    f"<tr>"
                    f"<td style='padding:7px 8px;border-bottom:1px solid #dde8ed;color:#0f2b35;'>{esc(item['label'])}</td>"
                    f"<td style='padding:7px 8px;border-bottom:1px solid #dde8ed;'>{item['value']:g}{esc(item['unit'])}</td>"
                    f"<td style='padding:7px 8px;border-bottom:1px solid #dde8ed;color:#8aabb6;'>"
                    f"{'≥' if item['higher_better'] else '≤'} {item['target']:g}{esc(item['unit'])}</td>"
                    f"<td style='padding:7px 8px;border-bottom:1px solid #dde8ed;'>{item['health']:.0f}/100</td>"
                    f"</tr>"
                    for item in sorted(prediction.get("feedback", []), key=lambda x: x["health"])
                )
                st.markdown(
                    "<table style='width:100%;border-collapse:collapse;font-size:12px;'>"
                    "<thead><tr style='color:#8aabb6;text-align:left;'>"
                    "<th style='padding:6px 8px;'>Signal</th>"
                    "<th style='padding:6px 8px;'>Recorded</th>"
                    "<th style='padding:6px 8px;'>Target</th>"
                    "<th style='padding:6px 8px;'>Health</th>"
                    "</tr></thead><tbody>"
                    + rows
                    + "</tbody></table>",
                    unsafe_allow_html=True,
                )

    with right:
        with st.container(border=True):
            st.markdown("#### Gate progress")
            gate = db.gate_progress(user["id"])
            gate_html = "".join(
                progress_row(item["name"], item["best"], item["passed"]) for item in gate
            )
            st.markdown(gate_html, unsafe_allow_html=True)

    st.markdown('<div style="height:10px;"></div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    with c1:
        if st.button("↻  Try again", type="primary", use_container_width=True):
            _start(procedure_id)
    with c2:
        if st.button("📊  View results", use_container_width=True):
            _goto("results")
    with c3:
        if st.button("←  Back to lab", use_container_width=True):
            st.session_state.last_result = None
            st.rerun()

    st.markdown('<div class="ds-divider"></div>', unsafe_allow_html=True)


def _render_lab_cards(user: dict) -> None:
    page_head(
        "SIMULATION LAB",
        "Choose a procedure",
        "Drag to rotate the mouth, scroll to zoom, and take instruments from the carrier.",
    )

    gate     = db.gate_progress(user["id"])
    unlocked = db.is_root_canal_unlocked(user["id"])

    for index in range(0, len(PROCEDURE_ORDER), 2):
        cols = st.columns(2, gap="large")
        for col, procedure_id in zip(cols, PROCEDURE_ORDER[index: index + 2]):
            meta     = PROCEDURES[procedure_id]
            with col:
                attempts = db.attempts_for(user["id"], procedure_id)
                best     = max((a["performance"] for a in attempts), default=0.0)
                locked   = procedure_id == "rootcanal" and not unlocked

                with st.container(border=True):
                    # Score accent strip
                    strip_color = "#10b981" if best >= 90 else "#0d9488" if best >= 70 else "#f59e0b" if best > 0 else "#dde8ed"
                    st.markdown(
                        f"""
                        <div class="ds-lab-card {'locked' if locked else ''}">
                          <div class="ds-lab-icon" style="{'background:#fffbeb;border-color:rgba(245,158,11,.2);' if locked else ''}">
                            {meta['icon']}
                          </div>
                          <div class="ds-lab-body">
                            <h3>{esc(meta['name'])}</h3>
                            <p>{esc(meta['description'])}</p>
                            <div class="ds-lab-meta">
                              <span>{len(attempts)} attempt{'s' if len(attempts) != 1 else ''}</span>
                              <span style="color:{strip_color};font-weight:700;">
                                {f"Best {best:.0f}" if attempts else "No score yet"}
                              </span>
                              <span>{esc(meta['duration'])}</span>
                            </div>
                          </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    st.markdown(
                        '<div style="margin:10px 0 8px;">'
                        + "".join(pill(tool, "muted") for tool in meta["tools"])
                        + "</div>",
                        unsafe_allow_html=True,
                    )
                    if locked:
                        st.button(
                            "🔒  Locked",
                            key=f"start_{procedure_id}",
                            disabled=True,
                            use_container_width=True,
                        )
                        st.caption(
                            "Unlocks when anaesthesia, extraction and implant each score above 90."
                        )
                    else:
                        if st.button(
                            "Enter lab  →",
                            key=f"start_{procedure_id}",
                            type="primary",
                            use_container_width=True,
                        ):
                            _start(procedure_id)

        st.markdown('<div style="height:8px;"></div>', unsafe_allow_html=True)

    # ── Gate card ─────────────────────────────────────────────────────────
    st.markdown('<div style="height:10px;"></div>', unsafe_allow_html=True)
    gate_html = "".join(progress_row(item["name"], item["best"], item["passed"]) for item in gate)
    st.markdown(
        f"""
        <div class="ds-card" style="display:grid;grid-template-columns:1.2fr .8fr;gap:28px;align-items:center;padding:24px 28px;">
          <div>
            <div class="ds-eyebrow">ROOT CANAL UNLOCK GATE</div>
            <h3 style="margin:6px 0 6px;">Score more than 90 in each of the first three procedures.</h3>
            <p style="font-size:13px;color:#5d7f8c;">
              Your best attempt for each procedure counts. The fourth simulation unlocks
              automatically once all three bars turn green.
            </p>
          </div>
          <div>{gate_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ── How-to cards ──────────────────────────────────────────────────────
    st.markdown('<div style="height:22px;"></div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="ds-eyebrow" style="margin-bottom:12px;">HOW TO USE THE LAB</div>',
        unsafe_allow_html=True,
    )
    cols = st.columns(4, gap="medium")
    for col, (title, body) in zip(cols, LAB_CONTROLS):
        with col:
            st.markdown(
                f'<div class="ds-card" style="padding:16px 18px;">'
                f'<div class="ds-eyebrow" style="font-size:10px;margin-bottom:6px;">{esc(title)}</div>'
                f'<p style="font-size:12.5px;">{esc(body)}</p>'
                f'</div>',
                unsafe_allow_html=True,
            )
