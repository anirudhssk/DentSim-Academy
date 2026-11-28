"""Visual language for the Streamlit app: dark clinical theme + HTML helpers."""

from __future__ import annotations

import html
from typing import Any

import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {
  --ds-bg: #07131a;
  --ds-panel: #0d2029;
  --ds-panel-2: #102a35;
  --ds-line: rgba(112, 190, 200, .18);
  --ds-teal: #3dd6c4;
  --ds-teal-2: #17a99f;
  --ds-text: #e9f6f8;
  --ds-muted: #8fb0ba;
  --ds-amber: #f0bd55;
  --ds-red: #ef7b7b;
  --ds-green: #5fe0b0;
  --ds-radius: 18px;
}

html, body, [class*="css"] { font-family: Inter, "Segoe UI", system-ui, sans-serif; }
.stApp {
  background:
    radial-gradient(1100px 600px at 85% -10%, rgba(23, 169, 159, .16), transparent 60%),
    radial-gradient(900px 500px at 5% 5%, rgba(38, 90, 115, .22), transparent 55%),
    linear-gradient(180deg, #07131a 0%, #081820 55%, #061117 100%);
  color: var(--ds-text);
}
[data-testid="stAppViewContainer"] { background: transparent; }
[data-testid="stHeader"] { background: transparent; height: 0; }
[data-testid="stToolbar"] { right: 1rem; }
#MainMenu, footer { visibility: hidden; }
.block-container { padding-top: 1.1rem; padding-bottom: 3rem; max-width: 1380px; }

/* Sidebar */
[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #0a1b23 0%, #07141b 100%);
  border-right: 1px solid var(--ds-line);
}
[data-testid="stSidebar"] .block-container { padding-top: 1rem; }
[data-testid="stSidebar"] * { color: var(--ds-text); }

/* Typography */
h1, h2, h3, h4 { color: var(--ds-text) !important; letter-spacing: -.02em; }
p, li, span, label { color: var(--ds-text); }
.ds-eyebrow { color: var(--ds-teal); font-size: 11px; font-weight: 800; letter-spacing: .18em; text-transform: uppercase; }
.ds-muted { color: var(--ds-muted) !important; }
.ds-small { font-size: 12px; }
.ds-page-title { font-size: clamp(30px, 3.4vw, 42px); font-weight: 800; line-height: 1.08; margin: 6px 0 8px; }
.ds-page-sub { color: var(--ds-muted); font-size: 15px; max-width: 760px; margin-bottom: 22px; }

/* Cards */
.ds-card {
  background: linear-gradient(160deg, rgba(17, 42, 53, .95), rgba(9, 24, 31, .97));
  border: 1px solid var(--ds-line);
  border-radius: var(--ds-radius);
  padding: 20px;
  box-shadow: 0 18px 44px rgba(0, 0, 0, .24);
  height: 100%;
}
.ds-card:hover { border-color: rgba(61, 214, 196, .42); }
.ds-card h3 { margin: 8px 0 6px; font-size: 17px; }
.ds-card p { color: var(--ds-muted); font-size: 13px; margin: 0; }
.ds-hazard { border-top: 3px solid var(--ds-amber); }
.ds-hazard.red { border-top-color: var(--ds-red); }
.ds-risk { float: right; font-size: 10px; font-weight: 800; letter-spacing: .08em; text-transform: uppercase; padding: 4px 9px; border-radius: 20px; background: rgba(240, 189, 85, .13); color: var(--ds-amber); }
.ds-risk.red { background: rgba(239, 123, 123, .13); color: var(--ds-red); }
.ds-icon { font-size: 28px; }

/* Hero */
.ds-hero {
  display: grid; grid-template-columns: 1.35fr .65fr; gap: 26px; align-items: stretch;
  background: linear-gradient(135deg, rgba(17, 54, 64, .85), rgba(8, 25, 33, .92));
  border: 1px solid var(--ds-line); border-radius: 26px; padding: 34px;
  box-shadow: 0 28px 70px rgba(0, 0, 0, .28); margin-bottom: 26px;
}
.ds-hero h1 { font-size: clamp(30px, 4vw, 48px); line-height: 1.04; margin: 10px 0 14px; }
.ds-hero p { color: #a9c6cf; font-size: 15px; max-width: 700px; }
.ds-hero-side { background: linear-gradient(160deg, #0c2530, #071820); border: 1px solid var(--ds-line); border-radius: 20px; padding: 22px; display: flex; flex-direction: column; justify-content: space-between; }
.ds-hero-score { font-size: 64px; font-weight: 800; letter-spacing: -.05em; line-height: 1; margin: 18px 0 4px; }
.ds-hero-score small { display: block; font-size: 11px; color: var(--ds-muted); font-weight: 600; letter-spacing: .1em; text-transform: uppercase; margin-top: 8px; }
.ds-hero-rows { border-top: 1px solid var(--ds-line); padding-top: 12px; }
.ds-hero-rows div { display: flex; justify-content: space-between; font-size: 12.5px; color: var(--ds-muted); padding: 5px 0; }
.ds-hero-rows strong { color: var(--ds-text); }
.ds-live { color: var(--ds-green); font-size: 10px; letter-spacing: .12em; text-transform: uppercase; }

/* Stats */
.ds-stat { background: rgba(14, 35, 44, .85); border: 1px solid var(--ds-line); border-radius: 16px; padding: 16px 18px; height: 100%; }
.ds-stat span { display: block; color: var(--ds-muted); font-size: 11px; letter-spacing: .06em; text-transform: uppercase; }
.ds-stat strong { display: block; font-size: 30px; font-weight: 800; margin: 4px 0 2px; }
.ds-stat small { color: var(--ds-muted); font-size: 11px; }

/* Pills + bands */
.ds-pill { display: inline-block; padding: 4px 10px; border-radius: 20px; font-size: 11px; font-weight: 700; background: rgba(61, 214, 196, .12); color: var(--ds-teal); margin: 2px 4px 2px 0; }
.ds-pill.good { background: rgba(95, 224, 176, .13); color: var(--ds-green); }
.ds-pill.watch { background: rgba(240, 189, 85, .14); color: var(--ds-amber); }
.ds-pill.critical { background: rgba(239, 123, 123, .14); color: var(--ds-red); }
.ds-pill.muted { background: rgba(143, 176, 186, .12); color: var(--ds-muted); }

/* Score ring */
.ds-ring-wrap { position: relative; width: 132px; height: 132px; flex-shrink: 0; }
.ds-ring { position: absolute; inset: 0; border-radius: 50%; background: conic-gradient(var(--ring) calc(var(--pct) * 1%), rgba(255,255,255,.07) 0); }
.ds-ring::after { content: ""; position: absolute; inset: 11px; border-radius: 50%; background: #0a1d25; border: 1px solid rgba(255,255,255,.05); }
.ds-ring-copy { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; z-index: 2; }
.ds-ring-copy strong { font-size: 30px; line-height: 1; }
.ds-ring-copy small { color: var(--ds-muted); font-size: 9px; letter-spacing: .12em; text-transform: uppercase; margin-top: 4px; }

/* Progress bars */
.ds-bar { height: 9px; border-radius: 6px; background: rgba(255,255,255,.08); overflow: hidden; margin: 8px 0 4px; }
.ds-bar > div { height: 100%; border-radius: 6px; background: linear-gradient(90deg, #16a89e, #4be3ce); }
.ds-bar > div.pass { background: linear-gradient(90deg, #1c9c75, #5fe0b0); }
.ds-bar > div.fail { background: linear-gradient(90deg, #b8752f, #f0bd55); }
.ds-gate-row { display: grid; grid-template-columns: 1fr 44px; gap: 12px; align-items: center; font-size: 12.5px; margin: 10px 0; }
.ds-gate-row strong { text-align: right; }
.ds-gate-label { display: flex; justify-content: space-between; color: var(--ds-muted); }

/* Theory */
.ds-theory h3 { font-size: 21px; }
.ds-theory .ds-num { color: var(--ds-teal); font-weight: 800; font-size: 12px; letter-spacing: .16em; }
.ds-keypoints { display: flex; flex-wrap: wrap; gap: 7px; margin-top: 12px; }
.ds-keypoints span { background: rgba(61, 214, 196, .1); color: #9df0e3; border: 1px solid rgba(61, 214, 196, .18); border-radius: 20px; padding: 4px 10px; font-size: 11px; font-weight: 600; }
.ds-locked { background: rgba(240, 189, 85, .08); border: 1px dashed rgba(240, 189, 85, .4); color: var(--ds-amber); padding: 10px 12px; border-radius: 10px; font-size: 12px; margin-top: 12px; }

/* Lab cards */
.ds-lab-card { display: flex; gap: 16px; align-items: center; }
.ds-lab-icon { width: 58px; height: 58px; border-radius: 15px; display: grid; place-items: center; font-size: 27px; background: rgba(61, 214, 196, .11); border: 1px solid rgba(61, 214, 196, .2); flex-shrink: 0; }
.ds-lab-body { flex: 1; min-width: 0; }
.ds-lab-body h3 { margin: 0 0 3px; }
.ds-lab-body p { margin: 0 0 8px; }
.ds-lab-meta { color: var(--ds-muted); font-size: 11px; display: flex; gap: 14px; flex-wrap: wrap; }
.ds-lab-card.locked { opacity: .72; }

/* Weakness cards */
.ds-weak { border-left: 3px solid var(--ds-red); background: rgba(239, 123, 123, .06); border-radius: 10px; padding: 12px 14px; margin-bottom: 10px; }
.ds-weak.watch { border-left-color: var(--ds-amber); background: rgba(240, 189, 85, .06); }
.ds-weak.good { border-left-color: var(--ds-green); background: rgba(95, 224, 176, .06); }
.ds-weak strong { display: block; font-size: 13px; margin-bottom: 3px; }
.ds-weak p { margin: 0; font-size: 12px; color: var(--ds-muted); }

/* Topbar */
.ds-topline { display: flex; align-items: center; gap: 10px; color: var(--ds-muted); font-size: 12px; letter-spacing: .06em; text-transform: uppercase; padding-top: 4px; }
.ds-topline strong { color: var(--ds-text); letter-spacing: 0; text-transform: none; font-size: 13px; }

/* Auth */
.ds-auth-wrap { max-width: 1180px; margin: 0 auto; padding-top: 3vh; }
.ds-auth-art { background: radial-gradient(circle at 25% 20%, #16485a, #081b24 68%); border: 1px solid var(--ds-line); border-radius: 26px; padding: 42px; min-height: 620px; display: flex; flex-direction: column; justify-content: center; box-shadow: 0 28px 70px rgba(0,0,0,.3); }
.ds-auth-art h1 { font-size: clamp(30px, 3.4vw, 46px); line-height: 1.05; }
.ds-auth-art p { color: #a9c6cf; font-size: 14.5px; }
.ds-auth-features { display: flex; flex-direction: column; gap: 10px; margin-top: 26px; color: #8ef0df; font-size: 13px; }
.ds-auth-glyph { font-size: 46px; }
.ds-demo { background: rgba(61, 214, 196, .07); border: 1px solid rgba(61, 214, 196, .2); border-radius: 12px; padding: 12px 14px; margin-top: 16px; }
.ds-demo strong { display: block; font-size: 12px; margin-bottom: 4px; }
.ds-demo span { display: block; font-family: ui-monospace, Consolas, monospace; font-size: 11px; color: var(--ds-muted); }

/* Streamlit controls */
.stButton > button {
  border-radius: 10px; border: 1px solid var(--ds-line); background: #0e2530; color: var(--ds-text);
  font-weight: 650; padding: .55rem 1rem; transition: all .15s ease;
}
.stButton > button:hover { border-color: var(--ds-teal); color: var(--ds-teal); background: #10303a; }
.stButton > button[kind="primary"] { background: linear-gradient(135deg, #17a99f, #0f8b84); border-color: transparent; color: #fff; box-shadow: 0 8px 20px rgba(23, 169, 159, .22); }
.stButton > button[kind="primary"]:hover { background: linear-gradient(135deg, #1fc0b4, #12978e); color: #fff; }
.stButton > button:disabled { opacity: .45; }
.stFormSubmitButton > button { width: 100%; }
div[data-testid="stForm"] { border: 1px solid var(--ds-line); background: rgba(12, 31, 39, .7); border-radius: 16px; padding: 18px; }
[data-testid="stTextInput"] input, [data-testid="stTextInput"] textarea {
  background: #081a22; color: var(--ds-text); border: 1px solid var(--ds-line); border-radius: 9px;
}
[data-testid="stTextInput"] input:focus { border-color: var(--ds-teal); box-shadow: 0 0 0 3px rgba(61, 214, 196, .12); }
[data-testid="stSelectbox"] > div > div { background: #081a22; border-color: var(--ds-line); color: var(--ds-text); }
[data-testid="stMetric"] { background: rgba(14, 35, 44, .8); border: 1px solid var(--ds-line); border-radius: 14px; padding: 12px 14px; }
[data-testid="stMetricLabel"] { color: var(--ds-muted); }
[data-testid="stMetricValue"] { color: var(--ds-text); }
.stTabs [data-baseweb="tab-list"] { gap: 6px; border-bottom: 1px solid var(--ds-line); }
.stTabs [data-baseweb="tab"] { background: transparent; color: var(--ds-muted); border-radius: 9px 9px 0 0; padding: 8px 14px; }
.stTabs [aria-selected="true"] { background: rgba(61, 214, 196, .1); color: var(--ds-teal); }
div[data-testid="stExpander"] { background: rgba(12, 31, 39, .65); border: 1px solid var(--ds-line); border-radius: 14px; }
div[data-testid="stExpander"] summary { color: var(--ds-text); }
div[data-testid="stPopover"] button { border-radius: 10px; }
[data-testid="stDataFrame"] { border: 1px solid var(--ds-line); border-radius: 12px; overflow: hidden; }
.stAlert { border-radius: 12px; }
[data-testid="stToast"] { background: #0f2b35; border: 1px solid var(--ds-line); }
[data-testid="stSidebar"] .stButton > button { text-align: left; justify-content: flex-start; }
[data-testid="stSidebar"] .stButton > button[kind="primary"] { background: rgba(61, 214, 196, .13); color: var(--ds-teal); border: 1px solid rgba(61, 214, 196, .32); box-shadow: none; }
[data-testid="stSidebar"] .stButton > button[kind="secondary"] { background: transparent; border-color: transparent; color: #a9c6cf; }
[data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover { background: rgba(255,255,255,.05); color: #fff; }

.ds-divider { height: 1px; background: var(--ds-line); margin: 22px 0; }
.ds-inline { display: flex; align-items: center; gap: 14px; flex-wrap: wrap; }
.ds-spacer { height: 10px; }
@media (max-width: 900px) {
  .ds-hero { grid-template-columns: 1fr; padding: 24px; }
  .ds-auth-art { min-height: auto; padding: 28px; }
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


def ring(score: float, label: str = "performance", colour: str = "#3dd6c4") -> str:
    pct = max(0.0, min(100.0, float(score)))
    return (
        f'<div class="ds-ring-wrap"><div class="ds-ring" style="--pct:{pct};--ring:{colour}"></div>'
        f'<div class="ds-ring-copy"><strong>{score:.0f}</strong><small>{esc(label)}</small></div></div>'
    )


def band_colour(score: float) -> str:
    if score >= 90:
        return "#5fe0b0"
    if score >= 80:
        return "#3dd6c4"
    if score >= 70:
        return "#f0bd55"
    return "#ef7b7b"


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
