"""Shared UI refinements for the modern learning workspace."""

from __future__ import annotations

import streamlit as st

LEARNING_CSS = """
<style>
:root {
  --bg: #f5f8fb;
  --surface: #ffffff;
  --surface-2: #f2f7f9;
  --border: #e1eaee;
  --teal: #0f9b8e;
  --teal-2: #0d7d73;
  --teal-muted: #e8f7f4;
  --ink: #15333d;
  --muted: #66808a;
  --shadow-sm: 0 2px 8px rgba(21,51,61,.045);
  --shadow: 0 10px 32px rgba(21,51,61,.07);
}
.stApp { background: #f5f8fb; }
.block-container { max-width: 1320px; padding-top: 1.1rem; padding-bottom: 3rem; }
[data-testid="stSidebar"] { background: #fff !important; border-right: 1px solid #e4ecef !important; }
[data-testid="stSidebar"] * { color: #244550 !important; }
[data-testid="stSidebar"] p, [data-testid="stSidebar"] small { color: #6c8790 !important; }
[data-testid="stSidebar"] .stButton > button {
  border-radius: 11px !important; margin: 2px 0;
  color: #536f79 !important; font-weight: 600;
}
[data-testid="stSidebar"] .stButton > button[kind="primary"] {
  color: #0b766d !important; background: #e7f7f4 !important;
  border: 1px solid #ccece6 !important; box-shadow: none !important;
}
[data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover {
  background: #f4f8fa !important; color: #15333d !important;
}
.ds-topline { padding: 5px 0 12px; letter-spacing: .02em; text-transform: none; }
.ds-page-title { margin-top: 3px; }
.ds-page-sub { line-height: 1.65; }
.ds-card, [data-testid="stVerticalBlockBorderWrapper"] > div {
  border-radius: 18px !important; box-shadow: 0 2px 10px rgba(21,51,61,.04) !important;
}
.stButton > button { min-height: 42px; border-radius: 11px !important; font-weight: 650; }
.stButton > button[kind="primary"] { background: #108f84 !important; border-color: #108f84 !important; }
[data-testid="stMetric"] { border-radius: 16px !important; }
[data-testid="stDataFrame"] { border-radius: 15px; }

.lp-welcome {
  display:grid; grid-template-columns:minmax(0,1.35fr) minmax(240px,.65fr);
  gap:28px; align-items:center; padding:32px 36px; margin:12px 0 20px;
  background:linear-gradient(115deg,#fff 0%,#f2fbf9 68%,#f9fcf6 100%);
  border:1px solid #dceee9; border-radius:24px; box-shadow:var(--shadow);
}
.lp-kicker { color:#108f84; font-size:10px; font-weight:800; letter-spacing:.16em; text-transform:uppercase; }
.lp-welcome h1 { font-size:clamp(30px,3.3vw,43px); line-height:1.1; letter-spacing:-.045em; margin:10px 0 12px; color:#15333d !important; }
.lp-welcome p { color:#66808a; max-width:680px; line-height:1.7; margin:0; }
.lp-score-tile { background:#fff; border:1px solid #e1ecef; border-radius:18px; padding:20px 22px; box-shadow:var(--shadow-sm); }
.lp-score-label { font-size:10px; color:#728c95; font-weight:750; text-transform:uppercase; letter-spacing:.1em; }
.lp-score-value { font-size:42px; font-weight:800; line-height:1.1; letter-spacing:-.05em; color:#15333d; margin-top:7px; }
.lp-score-note { font-size:12px; color:#66808a; margin-top:3px; }
.lp-section-head { display:flex; justify-content:space-between; align-items:end; gap:18px; margin:28px 0 14px; }
.lp-section-head h2 { margin:4px 0 0; font-size:23px; letter-spacing:-.03em; color:#15333d !important; }
.lp-section-head p { color:#66808a; margin:3px 0 0; font-size:13px; }
.lp-focus {
  display:grid; grid-template-columns:auto 1fr; gap:16px; align-items:center;
  border:1px solid #dbece8; border-radius:18px; background:#fff; padding:20px 22px;
  box-shadow:var(--shadow-sm); min-height:136px;
}
.lp-focus-icon { width:48px; height:48px; display:grid; place-items:center; background:#e8f7f4; border-radius:14px; font-size:23px; }
.lp-focus h3 { margin:4px 0 5px; font-size:18px; color:#15333d !important; }
.lp-focus p { margin:0; color:#66808a; font-size:13px; line-height:1.55; }
.lp-procedure {
  background:#fff; border:1px solid #e1eaee; border-radius:17px; padding:19px;
  min-height:190px; box-shadow:var(--shadow-sm); transition:transform .18s,border-color .18s,box-shadow .18s;
}
.lp-procedure:hover { transform:translateY(-2px); border-color:#b9e3dc; box-shadow:var(--shadow); }
.lp-procedure-top { display:flex; align-items:center; gap:12px; }
.lp-procedure-icon { width:42px; height:42px; border-radius:13px; display:grid; place-items:center; background:#eef8f6; font-size:21px; }
.lp-procedure h3 { margin:0; font-size:15px; letter-spacing:-.01em; color:#15333d !important; }
.lp-procedure-meta { color:#718a93; font-size:11px; margin:12px 0 0; }
.lp-score-track { height:6px; border-radius:99px; background:#edf2f4; overflow:hidden; margin-top:7px; }
.lp-score-track span { display:block; height:100%; border-radius:99px; background:linear-gradient(90deg,#19a394,#58cdb6); }
.lp-locked { color:#9a6a17; background:#fff8e8; border:1px solid #f4e4b9; border-radius:999px; padding:4px 9px; font-size:10px; font-weight:700; }
.lp-ready { color:#13796f; background:#e8f7f4; border:1px solid #d2eee8; border-radius:999px; padding:4px 9px; font-size:10px; font-weight:700; }
.lp-note {
  display:flex; align-items:center; gap:16px; padding:22px 24px;
  background:#f0f8f6; border:1px solid #dceee9; border-radius:18px; margin:20px 0;
}
.lp-note-mark { width:42px; height:42px; display:grid; place-items:center; border-radius:13px; background:#fff; font-size:20px; flex:none; }
.lp-note h3 { font-size:16px; margin:0 0 4px; color:#15333d !important; }
.lp-note p { margin:0; font-size:13px; color:#66808a; line-height:1.55; }

@media (max-width: 900px) {
  .lp-welcome { grid-template-columns:1fr; padding:24px; }
  .lp-section-head { align-items:start; flex-direction:column; }
}
@media (max-width: 640px) {
  .block-container { padding-left:1rem; padding-right:1rem; }
  .lp-welcome { padding:21px; }
  .lp-focus { grid-template-columns:1fr; }
}
</style>
"""

def inject_learning_ui() -> None:
    st.markdown(LEARNING_CSS, unsafe_allow_html=True)
