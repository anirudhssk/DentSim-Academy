"""Results, progress graphs and coaching — for students and their mentors."""

from __future__ import annotations

from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from .. import db
from ..content import PROCEDURES
from ..ml import FEATURES, FEATURE_INFO, analyse, get_model, model_info, skill_axes
from ..theme import band_colour, esc, page_head, pill, progress_row, ring, weakness_card

# ── Chart palette (light theme friendly) ─────────────────────────────────────
GRID  = "rgba(221,232,237,.8)"
TEXT  = "#5d7f8c"
TEAL  = "#0d9488"
GREEN = "#10b981"
AMBER = "#f59e0b"
RED   = "#ef4444"
INK   = "#0f2b35"


def _style(fig: go.Figure, height: int = 300) -> go.Figure:
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=TEXT, family="Inter, Segoe UI, sans-serif", size=12),
        margin=dict(l=12, r=12, t=34, b=12),
        height=height,
        showlegend=False,
        hoverlabel=dict(
            bgcolor="#ffffff",
            bordercolor="rgba(13,148,136,.3)",
            font=dict(color=INK),
        ),
    )
    fig.update_xaxes(
        gridcolor=GRID, zeroline=False, linecolor=GRID,
        tickfont=dict(color=TEXT),
    )
    fig.update_yaxes(
        gridcolor=GRID, zeroline=False, linecolor=GRID,
        tickfont=dict(color=TEXT),
    )
    return fig


def _chart_config() -> dict[str, Any]:
    return {"displayModeBar": False, "responsive": True}


# ── Entry point ───────────────────────────────────────────────────────────────

def render_results(user: dict) -> None:
    if user["role"] == "mentor":
        _render_mentor(user)
    else:
        page_head(
            "YOUR PROGRESS",
            "Your results",
            "Every simulation, every signal and a plain-language view of where to improve.",
        )
        _render_student(user, own=True)


# ── Mentor dashboard ──────────────────────────────────────────────────────────

def _render_mentor(mentor: dict) -> None:
    head, action = st.columns([6, 1.2], vertical_alignment="center")
    with head:
        page_head(
            "MENTOR DASHBOARD",
            "Student results",
            "You only see students who accepted your request. Results are read-only.",
        )
    with action:
        if st.button("➕  Add student", type="primary", use_container_width=True):
            st.session_state.show_add_student = not st.session_state.get("show_add_student", False)

    if st.session_state.get("show_add_student"):
        with st.form("add_student_form", clear_on_submit=True):
            st.markdown("**Send a mentorship request**")
            st.caption(
                "Enter the student ID shown on their profile. "
                "They must accept before their results become visible."
            )
            student_code = st.text_input("Student ID", placeholder="STU-1002")
            submitted = st.form_submit_button(
                "Send request", type="primary", use_container_width=True
            )
        if submitted:
            ok, message = db.create_mentor_request(mentor["id"], student_code)
            if ok:
                st.toast(message, icon="📨")
                st.session_state.show_add_student = False
                st.rerun()
            else:
                st.error(message)

    waiting = db.requests_sent_by(mentor["id"], "pending")
    if waiting:
        with st.expander(f"⏳ Waiting for acceptance ({len(waiting)})"):
            for request in waiting:
                st.markdown(
                    f"**{esc(request['student_name'])}** · {esc(request['student_code'])} "
                    f"— request sent {request['created_at'][:10]}"
                )

    students = db.linked_students(mentor["id"])
    if not students:
        st.markdown(
            """
            <div class="ds-card" style="text-align:center;padding:60px 24px;margin-top:14px;">
              <div style="font-size:48px;">🧑‍🎓</div>
              <h3 style="margin-top:14px;">No linked students yet</h3>
              <p style="max-width:480px;margin:8px auto 0;color:#5d7f8c;">
                Use <strong>Add student</strong> with their student ID.
                When they accept your request, their full results dashboard appears here.
              </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    options = {f"{s['name']} · {s['student_id']}": s for s in students}
    current = st.session_state.get("mentor_student")
    labels  = list(options)
    index   = next(
        (i for i, label in enumerate(labels) if options[label]["id"] == current), 0
    )
    chosen  = st.selectbox("Student", labels, index=index, label_visibility="collapsed")
    student = options[chosen]
    st.session_state.mentor_student = student["id"]

    _render_student(student, own=False)


# ── Shared student dashboard ──────────────────────────────────────────────────

def _render_student(student: dict, *, own: bool) -> None:
    attempts  = db.attempts_for(student["id"])
    gate      = db.gate_progress(student["id"])
    unlocked  = db.is_root_canal_unlocked(student["id"])

    if not attempts:
        st.markdown(
            f"""
            <div class="ds-card" style="text-align:center;padding:60px 24px;margin-top:14px;">
              <div style="font-size:48px;">📊</div>
              <h3 style="margin-top:14px;">No simulation results yet</h3>
              <p style="max-width:480px;margin:8px auto 0;color:#5d7f8c;">
                {"Complete a simulation in the lab to see graphs, gate progress and coaching here."
                 if own else "This student has not completed a simulation yet."}
              </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if own:
            st.markdown('<div style="height:14px;"></div>', unsafe_allow_html=True)
            if st.button("🧪  Open the simulation lab", type="primary"):
                st.session_state.page = "lab"
                st.rerun()
        return

    scores   = [a["performance"] for a in attempts]
    best     = max(scores)
    average  = sum(scores) / len(scores)
    latest   = attempts[-1]
    previous = attempts[-2] if len(attempts) > 1 else None
    delta    = latest["performance"] - previous["performance"] if previous else None
    half     = max(1, len(attempts) // 2)
    first_avg  = sum(a["performance"] for a in attempts[:half]) / half
    latest_avg = sum(a["performance"] for a in attempts[-half:]) / half

    # ── Summary metrics ───────────────────────────────────────────────────
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Best performance", f"{best:.1f}", "out of 100")
    c2.metric("Average", f"{average:.1f}", f"{latest_avg - first_avg:+.1f} vs first half")
    c3.metric(
        "Attempts", len(attempts),
        f"{len(set(a['procedure_id'] for a in attempts))} procedures"
    )
    c4.metric(
        "Root canal",
        "Unlocked" if unlocked else "Locked",
        "Ready to practise" if unlocked else f"{sum(1 for g in gate if g['passed'])}/3 gate passed",
    )

    st.markdown('<div style="height:16px;"></div>', unsafe_allow_html=True)

    # ── Charts row 1 ─────────────────────────────────────────────────────
    left, right = st.columns([1.45, 1], gap="large")

    with left:
        with st.container(border=True):
            st.markdown("#### Performance over attempts")
            st.caption("Random Forest predicted score · dashed line is the 90-point unlock gate")
            labels = [f"#{i + 1}" for i in range(len(attempts))]
            hover  = [
                f"{PROCEDURES[a['procedure_id']]['name']}<br>{a['created_at'][:10]}<br>{a['performance']:.1f}/100"
                for a in attempts
            ]
            fig = go.Figure()
            fig.add_trace(
                go.Scatter(
                    x=labels, y=scores,
                    mode="lines+markers",
                    line=dict(color=TEAL, width=3, shape="spline", smoothing=0.5),
                    marker=dict(
                        size=9,
                        color=[band_colour(s) for s in scores],
                        line=dict(color="#ffffff", width=2),
                    ),
                    text=hover,
                    hovertemplate="%{text}<extra></extra>",
                    fill="tozeroy",
                    fillcolor="rgba(13,148,136,.07)",
                )
            )
            fig.add_hline(
                y=90,
                line=dict(color=GREEN, width=1.5, dash="dash"),
                annotation_text="Unlock gate 90",
                annotation_position="top left",
                annotation_font=dict(color=GREEN, size=10),
            )
            fig.update_yaxes(range=[0, 105], title="Performance")
            _style(fig, 310)
            st.plotly_chart(fig, use_container_width=True, config=_chart_config())

    with right:
        with st.container(border=True):
            st.markdown("#### Skill profile")
            st.caption("Latest attempt · 0–100 per axis")
            axes   = skill_axes(latest["features"])
            theta  = [item["axis"] for item in axes]
            values = [round(float(item["value"]), 1) for item in axes]
            fig = go.Figure(
                go.Scatterpolar(
                    r=values + [values[0]],
                    theta=theta + [theta[0]],
                    fill="toself",
                    fillcolor="rgba(13,148,136,.12)",
                    line=dict(color=TEAL, width=2),
                    marker=dict(size=5, color=TEAL),
                    hovertemplate="%{theta}: %{r:.0f}/100<extra></extra>",
                )
            )
            fig.update_layout(
                polar=dict(
                    bgcolor="rgba(0,0,0,0)",
                    radialaxis=dict(
                        visible=True, range=[0, 100],
                        gridcolor=GRID,
                        tickfont=dict(color=TEXT, size=9),
                        angle=90, tickangle=90,
                    ),
                    angularaxis=dict(gridcolor=GRID, tickfont=dict(color=TEXT, size=10)),
                )
            )
            _style(fig, 310)
            st.plotly_chart(fig, use_container_width=True, config=_chart_config())

    # ── Weakness coaching ─────────────────────────────────────────────────
    feedback = latest.get("feedback") or analyse(latest["features"])
    weak   = [item for item in feedback if item.get("health", 100) < 80]
    strong = sorted(feedback, key=lambda item: item.get("health", 0), reverse=True)[:2]

    left, right = st.columns([1.35, 1], gap="large")
    with left:
        with st.container(border=True):
            st.markdown(f"#### Where {'you are' if own else 'this student is'} lacking")
            st.caption(f"Based on the latest attempt · {PROCEDURES[latest['procedure_id']]['name']}")
            if weak:
                for item in weak[:4]:
                    st.markdown(weakness_card(item), unsafe_allow_html=True)
            else:
                st.success("✓ No weak signals in the latest attempt. Excellent work.", icon="✅")
            if strong:
                st.markdown(
                    '<div style="margin-top:10px;font-size:12px;color:#8aabb6;">Working well: '
                    + " ".join(pill(item["short"], "good") for item in strong)
                    + "</div>",
                    unsafe_allow_html=True,
                )

    with right:
        with st.container(border=True):
            st.markdown("#### Gate progress")
            st.caption("Best score per procedure · above 90 required")
            gate_html = "".join(
                progress_row(item["name"], item["best"], item["passed"]) for item in gate
            )
            st.markdown(gate_html, unsafe_allow_html=True)
            if unlocked:
                st.markdown(
                    '<div class="ds-pill good" style="margin-top:10px;">🔓 Root canal unlocked</div>',
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    '<div class="ds-pill watch" style="margin-top:10px;">🔒 Root canal locked</div>',
                    unsafe_allow_html=True,
                )

    st.markdown('<div style="height:16px;"></div>', unsafe_allow_html=True)

    # ── Signal breakdown + procedure bests ────────────────────────────────
    left, right = st.columns([1.5, 1], gap="large")

    with left:
        with st.container(border=True):
            st.markdown("#### Signal breakdown")
            st.caption("Latest attempt · bar length is health against target")
            items   = sorted(feedback, key=lambda item: item.get("health", 0))
            labels  = [item["short"] for item in items]
            health  = [float(item.get("health", 0)) for item in items]
            colours = [GREEN if v >= 80 else AMBER if v >= 55 else RED for v in health]
            custom  = [
                [
                    f"{item['value']:g}{item['unit']}",
                    f"{'≥' if item['higher_better'] else '≤'} {item['target']:g}{item['unit']}",
                ]
                for item in items
            ]
            fig = go.Figure(
                go.Bar(
                    x=health, y=labels,
                    orientation="h",
                    marker=dict(color=colours, line=dict(width=0)),
                    text=[f"{v:.0f}" for v in health],
                    textposition="outside",
                    textfont=dict(color=TEXT, size=10),
                    customdata=custom,
                    hovertemplate=(
                        "%{y}<br>Health %{x:.0f}/100<br>"
                        "Recorded %{customdata[0]} · target %{customdata[1]}<extra></extra>"
                    ),
                )
            )
            fig.update_xaxes(range=[0, 108], showgrid=True, title=None)
            fig.update_yaxes(showgrid=False, tickfont=dict(size=10))
            _style(fig, 360)
            fig.update_layout(margin=dict(l=110, r=16, t=16, b=10))
            st.plotly_chart(fig, use_container_width=True, config=_chart_config())

    with right:
        with st.container(border=True):
            st.markdown("#### Best score by procedure")
            st.caption("Dashed line = 90-point gate")
            proc_keys  = ["anesthesia", "extraction", "implant", "rootcanal"]
            proc_labels = [PROCEDURES[p]["name"] for p in proc_keys]
            proc_best   = [db.best_performance(student["id"], p) for p in proc_keys]
            fig = go.Figure(
                go.Bar(
                    x=proc_labels, y=proc_best,
                    marker=dict(
                        color=[
                            GREEN if v > 90 else TEAL if v >= 70 else AMBER if v >= 50 else RED
                            for v in proc_best
                        ],
                        line=dict(width=0),
                    ),
                    text=[f"{v:.0f}" if v else "—" for v in proc_best],
                    textposition="outside",
                    textfont=dict(color=TEXT, size=11),
                    hovertemplate="%{x}<br>Best %{y:.1f}/100<extra></extra>",
                )
            )
            fig.add_hline(y=90, line=dict(color=GREEN, width=1.5, dash="dash"))
            fig.update_yaxes(range=[0, 108], showgrid=True)
            fig.update_xaxes(tickfont=dict(size=9), tickangle=-20)
            _style(fig, 360)
            fig.update_layout(margin=dict(l=10, r=10, t=16, b=40))
            st.plotly_chart(fig, use_container_width=True, config=_chart_config())

    # ── Attempt history ────────────────────────────────────────────────────
    with st.container(border=True):
        st.markdown("#### Attempt history")
        st.caption("Newest first · every attempt is stored with its eleven signals")
        rows = []
        for attempt in reversed(attempts):
            rows.append(
                {
                    "Date":        attempt["created_at"][:10],
                    "Procedure":   PROCEDURES[attempt["procedure_id"]]["name"],
                    "Score":       round(attempt["performance"], 1),
                    "Band":        attempt["band"],
                    "Time (s)":    int(attempt["features"].get("procedure_time_sec", 0)),
                    "Instrument %": round(float(attempt["features"].get("instrument_selection_accuracy_pct", 0)), 0),
                    "Over-drill":  int(attempt["features"].get("overdrill_events_simulated", 0)),
                    "High risk":   int(attempt["features"].get("high_risk_attempt", 0)),
                }
            )
        frame = pd.DataFrame(rows)
        st.dataframe(
            frame,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Score": st.column_config.ProgressColumn(
                    "Score", min_value=0, max_value=100, format="%.1f"
                ),
                "Instrument %": st.column_config.NumberColumn(
                    "Instrument %", format="%d%%"
                ),
            },
        )

    # ── Model transparency ─────────────────────────────────────────────────
    with st.expander("How the Random Forest scores this"):
        info = model_info()
        c1, c2, c3 = st.columns(3)
        c1.metric("Band accuracy",    f"{info['band_accuracy'] * 100:.1f}%")
        c2.metric("Mean abs. error",  f"{info['mae']:.1f} pts")
        c3.metric("Training cases",   f"{info['n_total']:,}")
        st.caption(
            "Target: performance (0–100), modelled as a five-class classification problem. "
            "The band probabilities are combined with the training-set mean of each class and calibrated "
            "on a held-out split."
        )
        model = get_model()
        imp = sorted(model.feature_importance.items(), key=lambda item: item[1])
        fig = go.Figure(
            go.Bar(
                x=[v * 100 for _, v in imp],
                y=[FEATURE_INFO[k]["short"] for k, _ in imp],
                orientation="h",
                marker=dict(color=TEAL),
                hovertemplate="%{y}: %{x:.1f}% importance<extra></extra>",
            )
        )
        fig.update_xaxes(title="Feature importance (%)")
        fig.update_yaxes(showgrid=False, tickfont=dict(size=10))
        _style(fig, 300)
        fig.update_layout(margin=dict(l=130, r=16, t=16, b=10))
        st.plotly_chart(fig, use_container_width=True, config=_chart_config())

    # ── Bottom CTA (own view only) ─────────────────────────────────────────
    if own:
        st.markdown('<div style="height:12px;"></div>', unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        with c1:
            if st.button("🧪  Practise another procedure", type="primary", use_container_width=True):
                st.session_state.page = "lab"
                st.rerun()
        with c2:
            if st.button("📚  Review the theory", use_container_width=True):
                st.session_state.page = "procedures"
                st.rerun()
