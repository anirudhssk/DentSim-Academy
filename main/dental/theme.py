"""Visual language for the Streamlit app: clean white-teal-yellow clinical theme."""

from __future__ import annotations

import html
from typing import Any

import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&display=swap');

/* ─── Design Tokens ─────────────────────────────────────────── */
:root {
  --bg:          #f5f8fa;
  --surface:     #ffffff;
  --surface-2:   #f0f6f8;
  --border:      #dde8ed;
  --border-hover:#0d9488;

  --teal:        #0d9488;
  --teal-2:      #0f766e;
  --teal-3:      #134e4a;
  --teal-soft:   #ccfbf1;
  --teal-mid:    #2dd4bf;
  --teal-muted:  #e6f8f6;

  --yellow:      #f59e0b;
  --yellow-2:    #d97706;
  --yellow-soft: #fef3c7;
  --yellow-muted:#fffbeb;

  --ink:         #0f2b35;
  --ink-2:       #1e4556;
  --muted:       #5d7f8c;
  --muted-2:     #8aabb6;
  --light-text:  #b0cad2;

  --red:         #ef4444;
  --red-soft:    #fee2e2;
  --green:       #10b981;
  --green-soft:  #d1fae5;

  --radius-sm:   8px;
  --radius:      14px;
  --radius-lg:   20px;
  --radius-xl:   28px;

  --shadow-sm:   0 1px 3px rgba(15,43,53,.06), 0 2px 8px rgba(15,43,53,.04);
  --shadow:      0 4px 16px rgba(15,43,53,.08), 0 1px 4px rgba(15,43,53,.04);
  --shadow-lg:   0 12px 40px rgba(15,43,53,.12), 0 4px 12px rgba(15,43,53,.06);
  --shadow-teal: 0 8px 24px rgba(13,148,136,.22);
}

/* ─── Base Reset ────────────────────────────────────────────── */
*, *::before, *::after { box-sizing: border-box; }
html { scroll-behavior: smooth; }

html, body, [class*="css"] {
  font-family: Inter, "Segoe UI", system-ui, -apple-system, sans-serif;
  -webkit-font-smoothing: antialiased;
}

/* ─── App Shell ─────────────────────────────────────────────── */
.stApp {
  background: var(--bg);
  color: var(--ink);
}
[data-testid="stAppViewContainer"] { background: transparent; }
[data-testid="stHeader"] { background: transparent; height: 0; }
[data-testid="stToolbar"] { right: 1rem; }
#MainMenu, footer { visibility: hidden; }
.block-container {
  padding-top: 1.4rem;
  padding-bottom: 4rem;
  max-width: 1360px;
}

/* ─── Sidebar ───────────────────────────────────────────────── */
[data-testid="stSidebar"] {
  background: var(--ink) !important;
  border-right: 1px solid rgba(255,255,255,.08);
}
[data-testid="stSidebar"] .block-container { padding-top: 1.2rem; }
[data-testid="stSidebar"] *   { color: #e8f4f6 !important; }
[data-testid="stSidebar"] p   { color: #a0bfc8 !important; }
[data-testid="stSidebar"] small { color: #8aabb6 !important; }
[data-testid="stSidebar"] .stButton > button {
  text-align: left !important;
  justify-content: flex-start !important;
  color: #c8dfe5 !important;
  border-radius: 10px !important;
}
[data-testid="stSidebar"] .stButton > button[kind="primary"] {
  background: rgba(13,148,136,.22) !important;
  color: #2dd4bf !important;
  border: 1px solid rgba(13,148,136,.44) !important;
  box-shadow: none !important;
}
[data-testid="stSidebar"] .stButton > button[kind="secondary"] {
  background: transparent !important;
  border-color: transparent !important;
  color: #a0bfc8 !important;
}
[data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover {
  background: rgba(255,255,255,.07) !important;
  color: #fff !important;
}

/* ─── Typography ────────────────────────────────────────────── */
h1, h2, h3, h4 {
  color: var(--ink) !important;
  letter-spacing: -.025em;
  line-height: 1.2;
}
p, li, span, label { color: var(--ink); }

.ds-eyebrow {
  color: var(--teal);
  font-size: 11px;
  font-weight: 800;
  letter-spacing: .18em;
  text-transform: uppercase;
}
.ds-muted { color: var(--muted) !important; }
.ds-small { font-size: 12px; }
.ds-page-title {
  font-size: clamp(28px, 3.2vw, 40px);
  font-weight: 800;
  line-height: 1.1;
  margin: 6px 0 8px;
  color: var(--ink) !important;
}
.ds-page-sub {
  color: var(--muted);
  font-size: 15px;
  max-width: 760px;
  margin-bottom: 22px;
}

/* ─── Cards ─────────────────────────────────────────────────── */
.ds-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  padding: 22px;
  box-shadow: var(--shadow);
  height: 100%;
  transition: border-color .2s, box-shadow .2s;
}
.ds-card:hover {
  border-color: rgba(13,148,136,.3);
  box-shadow: var(--shadow-lg);
}
.ds-card h3 { margin: 8px 0 6px; font-size: 17px; color: var(--ink) !important; }
.ds-card p  { color: var(--muted); font-size: 13px; margin: 0; }

/* Hazard cards */
.ds-hazard { border-top: 3px solid var(--yellow); }
.ds-hazard.red { border-top-color: var(--red); }
.ds-risk {
  float: right;
  font-size: 10px; font-weight: 800;
  letter-spacing: .08em; text-transform: uppercase;
  padding: 4px 10px; border-radius: 20px;
  background: var(--yellow-soft); color: var(--yellow-2);
}
.ds-risk.red { background: var(--red-soft); color: var(--red); }
.ds-icon { font-size: 28px; }

/* ─── Hero Section ──────────────────────────────────────────── */
.ds-hero {
  display: grid;
  grid-template-columns: 1.35fr .65fr;
  gap: 28px;
  align-items: stretch;
  background: linear-gradient(135deg, #f0fbfa 0%, #e8f8f5 55%, #fffbf0 100%);
  border: 1px solid #c7ede8;
  border-radius: var(--radius-xl);
  padding: 38px;
  box-shadow: var(--shadow-lg);
  margin-bottom: 28px;
}
.ds-hero h1 {
  font-size: clamp(28px, 3.6vw, 44px);
  line-height: 1.08;
  margin: 10px 0 14px;
  color: var(--ink) !important;
}
.ds-hero p { color: var(--muted); font-size: 15px; max-width: 700px; }
.ds-hero-side {
  background: var(--ink);
  border-radius: var(--radius-lg);
  padding: 24px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  box-shadow: var(--shadow-teal);
}
.ds-hero-score {
  font-size: 60px;
  font-weight: 800;
  letter-spacing: -.05em;
  line-height: 1;
  margin: 16px 0 4px;
  color: var(--teal-mid) !important;
}
.ds-hero-score small {
  display: block;
  font-size: 11px;
  color: #8aabb6 !important;
  font-weight: 600;
  letter-spacing: .1em;
  text-transform: uppercase;
  margin-top: 8px;
}
.ds-hero-rows {
  border-top: 1px solid rgba(255,255,255,.12);
  padding-top: 14px;
}
.ds-hero-rows div {
  display: flex;
  justify-content: space-between;
  font-size: 12.5px;
  color: #8aabb6 !important;
  padding: 5px 0;
}
.ds-hero-rows strong { color: #e8f4f6 !important; }
.ds-live { color: var(--teal-mid) !important; font-size: 10px; letter-spacing: .12em; text-transform: uppercase; }

/* ─── Stat Cards ────────────────────────────────────────────── */
.ds-stat {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 18px 20px;
  height: 100%;
  box-shadow: var(--shadow-sm);
}
.ds-stat span {
  display: block;
  color: var(--muted) !important;
  font-size: 11px;
  letter-spacing: .06em;
  text-transform: uppercase;
}
.ds-stat strong {
  display: block;
  font-size: 30px;
  font-weight: 800;
  margin: 4px 0 2px;
  color: var(--ink) !important;
}
.ds-stat small { color: var(--muted) !important; font-size: 11px; }

/* ─── Pills ──────────────────────────────────────────────────── */
.ds-pill {
  display: inline-block;
  padding: 4px 11px;
  border-radius: 20px;
  font-size: 11px; font-weight: 700;
  background: var(--teal-muted);
  color: var(--teal-2);
  margin: 2px 4px 2px 0;
  border: 1px solid rgba(13,148,136,.15);
}
.ds-pill.good    { background: var(--green-soft); color: var(--green); border-color: rgba(16,185,129,.2); }
.ds-pill.watch   { background: var(--yellow-soft); color: var(--yellow-2); border-color: rgba(245,158,11,.2); }
.ds-pill.critical{ background: var(--red-soft); color: var(--red); border-color: rgba(239,68,68,.2); }
.ds-pill.muted   { background: var(--surface-2); color: var(--muted); border-color: var(--border); }

/* ─── Score Ring ─────────────────────────────────────────────── */
.ds-ring-wrap { position: relative; width: 132px; height: 132px; flex-shrink: 0; }
.ds-ring {
  position: absolute; inset: 0;
  border-radius: 50%;
  background: conic-gradient(var(--ring) calc(var(--pct) * 1%), #e2edf0 0);
}
.ds-ring::after {
  content: "";
  position: absolute; inset: 11px;
  border-radius: 50%;
  background: var(--surface);
  border: 1px solid var(--border);
}
.ds-ring-copy {
  position: absolute; inset: 0;
  display: flex; flex-direction: column;
  align-items: center; justify-content: center;
  z-index: 2;
}
.ds-ring-copy strong { font-size: 30px; line-height: 1; color: var(--ink) !important; }
.ds-ring-copy small  { color: var(--muted) !important; font-size: 9px; letter-spacing: .12em; text-transform: uppercase; margin-top: 4px; }

/* ─── Progress Bars ──────────────────────────────────────────── */
.ds-bar {
  height: 8px; border-radius: 6px;
  background: var(--surface-2);
  overflow: hidden; margin: 8px 0 4px;
  border: 1px solid var(--border);
}
.ds-bar > div {
  height: 100%; border-radius: 6px;
  background: linear-gradient(90deg, var(--teal), var(--teal-mid));
}
.ds-bar > div.pass { background: linear-gradient(90deg, var(--green), #34d399); }
.ds-bar > div.fail { background: linear-gradient(90deg, var(--yellow-2), var(--yellow)); }
.ds-gate-row { display: grid; grid-template-columns: 1fr 44px; gap: 12px; align-items: center; font-size: 12.5px; margin: 10px 0; }
.ds-gate-row strong { text-align: right; color: var(--ink) !important; }
.ds-gate-label { display: flex; justify-content: space-between; color: var(--muted); }

/* ─── Theory / Key-points ────────────────────────────────────── */
.ds-keypoints { display: flex; flex-wrap: wrap; gap: 7px; margin-top: 12px; }
.ds-keypoints span {
  background: var(--teal-muted);
  color: var(--teal-2);
  border: 1px solid rgba(13,148,136,.18);
  border-radius: 20px;
  padding: 4px 11px;
  font-size: 11px; font-weight: 600;
}
.ds-locked {
  background: var(--yellow-muted);
  border: 1px dashed rgba(245,158,11,.5);
  color: var(--yellow-2);
  padding: 10px 12px; border-radius: 10px;
  font-size: 12px; margin-top: 12px;
}

/* ─── Lab Cards ──────────────────────────────────────────────── */
.ds-lab-card { display: flex; gap: 16px; align-items: center; }
.ds-lab-icon {
  width: 58px; height: 58px;
  border-radius: 15px;
  display: grid; place-items: center;
  font-size: 27px;
  background: var(--teal-muted);
  border: 1px solid rgba(13,148,136,.2);
  flex-shrink: 0;
}
.ds-lab-body { flex: 1; min-width: 0; }
.ds-lab-body h3 { margin: 0 0 3px; color: var(--ink) !important; }
.ds-lab-body p  { margin: 0 0 8px; color: var(--muted); }
.ds-lab-meta { color: var(--muted); font-size: 11px; display: flex; gap: 14px; flex-wrap: wrap; }
.ds-lab-card.locked { opacity: .68; }

/* ─── Weakness Cards ─────────────────────────────────────────── */
.ds-weak {
  border-left: 3px solid var(--red);
  background: var(--red-soft);
  border-radius: 10px;
  padding: 12px 14px;
  margin-bottom: 10px;
}
.ds-weak.watch { border-left-color: var(--yellow); background: var(--yellow-muted); }
.ds-weak.good  { border-left-color: var(--green); background: var(--green-soft); }
.ds-weak strong { display: block; font-size: 13px; margin-bottom: 3px; color: var(--ink) !important; }
.ds-weak p { margin: 0; font-size: 12px; color: var(--muted); }

/* ─── Topbar ─────────────────────────────────────────────────── */
.ds-topline {
  display: flex; align-items: center; gap: 10px;
  color: var(--muted); font-size: 12px;
  letter-spacing: .06em; text-transform: uppercase;
  padding: 6px 0;
}
.ds-topline strong { color: var(--ink) !important; letter-spacing: 0; text-transform: none; font-size: 13px; }

/* ─── Auth Page ──────────────────────────────────────────────── */
.ds-auth-wrap { max-width: 1200px; margin: 0 auto; padding-top: 2vh; }

.ds-auth-art {
  position: relative;
  background:
    radial-gradient(ellipse 80% 60% at 25% 20%, rgba(13,148,136,.55), transparent 60%),
    radial-gradient(ellipse 60% 80% at 80% 80%, rgba(15,76,69,.7), transparent 55%),
    linear-gradient(145deg, #0f2b35 0%, #0c3d3a 55%, #071d26 100%);
  border: 1px solid rgba(13,148,136,.2);
  border-radius: var(--radius-xl);
  padding: 48px;
  min-height: 640px;
  display: flex; flex-direction: column; justify-content: center;
  box-shadow: var(--shadow-lg);
  overflow: hidden;
}
.ds-auth-art::before {
  content: '';
  position: absolute;
  width: 500px; height: 500px;
  border-radius: 50%;
  border: 1px solid rgba(45,212,191,.08);
  right: -200px; bottom: -200px;
  box-shadow:
    0 0 0 60px  rgba(45,212,191,.025),
    0 0 0 130px rgba(45,212,191,.015);
  pointer-events: none;
}
.ds-auth-art h1 {
  font-size: clamp(28px, 3vw, 42px);
  line-height: 1.1;
  color: #e8f4f6 !important;
  margin: 0 0 14px;
}
.ds-auth-art p { color: #90bfc8; font-size: 14.5px; max-width: 500px; }
.ds-auth-features {
  display: flex; flex-direction: column; gap: 10px;
  margin-top: 26px; font-size: 13px;
  color: var(--teal-mid) !important;
}
.ds-auth-features span { color: var(--teal-mid) !important; }
.ds-auth-glyph { font-size: 50px; }

.ds-demo {
  background: var(--teal-muted);
  border: 1px solid rgba(13,148,136,.2);
  border-radius: 12px;
  padding: 12px 14px;
  margin-top: 16px;
}
.ds-demo strong { display: block; font-size: 12px; margin-bottom: 4px; color: var(--teal-2) !important; }
.ds-demo span   { display: block; font-family: ui-monospace, Consolas, monospace; font-size: 11px; color: var(--muted); }

/* ─── Info band (home) ───────────────────────────────────────── */
.ds-info-band {
  background: var(--ink);
  color: #e8f4f6;
  border-radius: var(--radius-lg);
  padding: 32px 38px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 40px;
  box-shadow: var(--shadow-teal);
}
.ds-info-band h3 { font-size: 22px; color: #e8f4f6 !important; margin: 0 0 6px; }
.ds-info-band p  { color: #8aabb6 !important; max-width: 690px; margin: 0; }
.ds-info-stats   { display: flex; gap: 32px; flex-shrink: 0; }
.ds-info-stats strong { display: block; font-size: 30px; color: var(--teal-mid) !important; font-weight: 800; }
.ds-info-stats span   { font-size: 11px; color: #8aabb6 !important; text-transform: uppercase; letter-spacing: .08em; }

/* ─── Streamlit Control Overrides ────────────────────────────── */
.stButton > button {
  border-radius: var(--radius-sm) !important;
  border: 1px solid var(--border) !important;
  background: var(--surface) !important;
  color: var(--ink) !important;
  font-weight: 600;
  padding: .56rem 1rem;
  transition: border-color .15s, box-shadow .15s, background .15s, color .15s;
  box-shadow: var(--shadow-sm) !important;
}
.stButton > button:hover {
  border-color: var(--teal) !important;
  color: var(--teal) !important;
  background: var(--teal-muted) !important;
}
.stButton > button[kind="primary"] {
  background: var(--teal) !important;
  border-color: var(--teal) !important;
  color: #fff !important;
  box-shadow: var(--shadow-teal) !important;
}
.stButton > button[kind="primary"]:hover {
  background: var(--teal-2) !important;
  border-color: var(--teal-2) !important;
  color: #fff !important;
}
.stButton > button:disabled { opacity: .45; }
.stFormSubmitButton > button { width: 100%; }

div[data-testid="stForm"] {
  border: 1px solid var(--border) !important;
  background: var(--surface);
  border-radius: var(--radius) !important;
  padding: 18px;
  box-shadow: var(--shadow-sm);
}

[data-testid="stTextInput"] input,
[data-testid="stTextInput"] textarea {
  background: var(--surface) !important;
  color: var(--ink) !important;
  border: 1.5px solid var(--border) !important;
  border-radius: var(--radius-sm) !important;
}
[data-testid="stTextInput"] input:focus {
  border-color: var(--teal) !important;
  box-shadow: 0 0 0 3px rgba(13,148,136,.12) !important;
}

[data-testid="stSelectbox"] > div > div {
  background: var(--surface) !important;
  border-color: var(--border) !important;
  color: var(--ink) !important;
  border-radius: var(--radius-sm) !important;
}

[data-testid="stMetric"] {
  background: var(--surface) !important;
  border: 1px solid var(--border) !important;
  border-radius: var(--radius) !important;
  padding: 14px 16px;
  box-shadow: var(--shadow-sm) !important;
}
[data-testid="stMetricLabel"] p { color: var(--muted) !important; }
[data-testid="stMetricValue"]   { color: var(--ink) !important; }
[data-testid="stMetricDelta"] {
  background: #ecfdf5 !important;
  color: #065f46 !important;
  border: 1px solid #a7f3d0 !important;
  border-radius: 999px !important;
  padding: 2px 8px !important;
}
[data-testid="stMetricDelta"][style*="rgb(255, 43, 43)"],
[data-testid="stMetricDelta"]:has(svg[data-testid="stMetricDeltaIcon-Down"]) {
  background: #fef2f2 !important;
  color: #991b1b !important;
  border: 1px solid #fecaca !important;
}
[data-testid="stMetricDelta"] > div,
[data-testid="stMetricDelta"] span {
  color: inherit !important;
}

/* Selectbox dropdown & menus */
[data-baseweb="popover"],
[data-baseweb="menu"],
[data-baseweb="menu"] li {
  background: #ffffff !important;
  color: #0f2b35 !important;
}
[data-baseweb="menu"] li:hover {
  background: #f0fdfa !important;
  color: #0f766e !important;
}

/* Toast notifications */
[data-testid="stToast"] {
  background: #ffffff !important;
  color: #0f2b35 !important;
  border: 1px solid var(--border) !important;
}
[data-testid="stToast"] * {
  color: #0f2b35 !important;
}

.stTabs [data-baseweb="tab-list"] {
  gap: 4px;
  border-bottom: 2px solid var(--border) !important;
  background: transparent !important;
}
.stTabs [data-baseweb="tab"] {
  background: transparent !important;
  color: var(--muted) !important;
  border-radius: 8px 8px 0 0;
  padding: 9px 16px;
  font-weight: 600;
}
.stTabs [aria-selected="true"] {
  background: var(--teal-muted) !important;
  color: var(--teal-2) !important;
}

div[data-testid="stExpander"] {
  background: var(--surface) !important;
  border: 1px solid var(--border) !important;
  border-radius: var(--radius) !important;
  box-shadow: var(--shadow-sm);
}
div[data-testid="stExpander"] summary,
div[data-testid="stExpander"] summary *,
div[data-testid="stExpander"] details,
div[data-testid="stExpander"] p {
  background: var(--surface) !important;
  color: var(--ink) !important;
}

[data-testid="stDataFrame"] {
  border: 1px solid var(--border);
  border-radius: var(--radius);
  overflow: hidden;
  box-shadow: var(--shadow-sm);
}

/* Alert boxes (st.info / st.success / st.warning / st.error) — keep light bg + readable text */
.stAlert,
[data-testid="stAlert"] {
  border-radius: var(--radius) !important;
}
.stAlert > div,
[data-testid="stAlert"] > div {
  background-color: #f0f9ff !important;
  color: #0f2b35 !important;
  border: 1px solid #bae6fd !important;
  border-radius: var(--radius) !important;
}
.stAlert p,
.stAlert span,
.stAlert div,
[data-testid="stAlert"] p,
[data-testid="stAlert"] span,
[data-testid="stAlert"] div {
  color: #0f2b35 !important;
}

/* Notification popover button (white) + popover body */
[data-testid="stPopover"] > button,
[data-testid="stPopover"] button {
  background: #ffffff !important;
  background-color: #ffffff !important;
  color: #0f2b35 !important;
  border: 1.5px solid #cbd5e1 !important;
  border-radius: var(--radius-sm) !important;
  font-weight: 600 !important;
  box-shadow: var(--shadow-sm) !important;
}
[data-testid="stPopover"] > button:hover,
[data-testid="stPopover"] button:hover {
  background: #f8fafc !important;
  border-color: var(--teal) !important;
  color: var(--teal) !important;
}
[data-testid="stPopover"] > button * {
  color: #0f2b35 !important;
}
[data-testid="stPopoverBody"],
[data-testid="stPopoverBody"] > div {
  background: #ffffff !important;
  color: #0f2b35 !important;
}
[data-testid="stPopoverBody"] p,
[data-testid="stPopoverBody"] span,
[data-testid="stPopoverBody"] h4 {
  color: #0f2b35 !important;
}

[data-testid="stVerticalBlockBorderWrapper"] > div {
  border-color: var(--border) !important;
  border-radius: var(--radius) !important;
  background: var(--surface) !important;
  color: var(--ink) !important;
  box-shadow: var(--shadow-sm);
}

/* ─── Utilities ──────────────────────────────────────────────── */
.ds-divider { height: 1px; background: var(--border); margin: 22px 0; }
.ds-inline  { display: flex; align-items: center; gap: 14px; flex-wrap: wrap; }
.ds-spacer  { height: 10px; }

/* ─── Responsive ─────────────────────────────────────────────── */
@media (max-width: 900px) {
  .ds-hero { grid-template-columns: 1fr; padding: 26px; }
  .ds-auth-art { min-height: auto; padding: 30px; }
  .ds-info-band { flex-direction: column; align-items: flex-start; }
}
</style>
"""


def inject_theme() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def esc(value: Any) -> str:
    return html.escape(str(value), quote=True)


def page_head(eyebrow: str, title: str, subtitle: str = "") -> None:
    st.markdown(
        f'<div class="ds-eyebrow">{esc(eyebrow)}</div>'
        f'<div class="ds-page-title">{esc(title)}</div>'
        + (f'<div class="ds-page-sub">{esc(subtitle)}</div>' if subtitle else ""),
        unsafe_allow_html=True,
    )


def stat_card(label: str, value: Any, note: str = "") -> str:
    return (
        f'<div class="ds-stat"><span>{esc(label)}</span><strong>{esc(value)}</strong>'
        f'<small>{esc(note)}</small></div>'
    )


def ring(score: float, label: str = "performance", colour: str = "#0d9488") -> str:
    pct = max(0.0, min(100.0, float(score)))
    return (
        f'<div class="ds-ring-wrap"><div class="ds-ring" style="--pct:{pct};--ring:{colour}"></div>'
        f'<div class="ds-ring-copy"><strong>{score:.0f}</strong><small>{esc(label)}</small></div></div>'
    )


def band_colour(score: float) -> str:
    if score >= 90:
        return "#10b981"   # green
    if score >= 80:
        return "#0d9488"   # teal
    if score >= 70:
        return "#f59e0b"   # amber/yellow
    return "#ef4444"       # red


def progress_row(label: str, value: float, passed: bool, suffix: str = "") -> str:
    width = max(2.0, min(100.0, float(value)))
    cls = "pass" if passed else "fail"
    shown = f"{value:.0f}{suffix}" if value else "—"
    return (
        f'<div class="ds-gate-row"><div><div class="ds-gate-label"><span>{esc(label)}</span>'
        f'<span>{esc(shown)}</span></div><div class="ds-bar"><div class="{cls}" style="width:{width}%"></div></div></div>'
        f'<strong>{"✓" if passed else ""}</strong></div>'
    )


def pill(text: str, tone: str = "") -> str:
    return f'<span class="ds-pill {esc(tone)}">{esc(text)}</span>'


def weakness_card(item: dict[str, Any]) -> str:
    tone = item.get("severity", "critical")
    value = item.get("value", 0)
    unit = item.get("unit", "")
    target = item.get("target", 0)
    direction = "≥" if item.get("higher_better") else "≤"
    return (
        f'<div class="ds-weak {esc(tone)}"><strong>{esc(item.get("short", ""))} '
        f'<span class="ds-muted">· {value:g}{esc(unit)} (target {direction} {target:g}{esc(unit)})</span></strong>'
        f'<p>{esc(item.get("message", ""))}</p></div>'
    )
