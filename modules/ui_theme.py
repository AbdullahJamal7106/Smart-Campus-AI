# ui_theme.py - shared design system for the Smart Campus app.
#
# One place for colours, type, textures and every custom CSS class used by
# app.py, ui_components.py and ui_member2.py. Call apply_custom_theme() once at
# the top of every script run (Streamlit drops un-re-emitted elements between
# runs, so the stylesheet has to be emitted each time).

import html

import streamlit as st

# ---------------------------------------------------------------- palette
# Warm paper + ink, with a blue primary, green for success, brick / ochre accents.
PALETTE = {
    "paper": "#f5f3ee",
    "surface": "#fffefb",
    "surface_2": "#f8f6f0",
    "line": "#e2ded2",
    "line_soft": "#eeebe2",
    "ink": "#1f2430",
    "ink_2": "#4a5160",
    "ink_3": "#7b8191",
    "primary": "#3454d1",
    "primary_100": "#e8ecfb",
    "ok": "#2f8a5b",
    "brick": "#c4502f",
    "ochre": "#c98a1b",
    "slate": "#3d6a8f",
}

# Categorical colours for charts (distinct in hue AND lightness).
CHART_CATEGORICAL = ["#3454d1", "#e0a030", "#2f8a5b", "#c4502f", "#7a5fc0"]
CHART_OUTCOME = {"Approved": "#2f8a5b", "Blocked": "#c4502f"}

_CSS = """
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Source+Serif+4:opsz,wght@8..60,500;8..60,600;8..60,700&display=swap');

:root {
  --paper: #f5f3ee;
  --surface: #fffefb;
  --surface-2: #f8f6f0;
  --line: #e2ded2;
  --line-soft: #eeebe2;
  --ink: #1f2430;
  --ink-2: #4a5160;
  --ink-3: #7b8191;
  --primary: #3454d1;
  --primary-600: #2a45b0;
  --primary-100: #e8ecfb;
  --ok: #2f8a5b;
  --ok-100: #e2f3ea;
  --brick: #c4502f;
  --brick-100: #fae6df;
  --ochre: #c98a1b;
  --ochre-100: #fbf0d6;
  --slate: #3d6a8f;
  --slate-100: #e1ecf4;
  --serif: 'Source Serif 4', Georgia, 'Times New Roman', serif;
  --sans: 'IBM Plex Sans', 'Segoe UI', system-ui, sans-serif;
  --mono: 'IBM Plex Mono', ui-monospace, Menlo, Consolas, monospace;
}

/* ---------- page: paper colour + fine grain ---------- */
.stApp,
[data-testid="stAppViewContainer"] {
  background-color: var(--paper);
  background-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='180' height='180'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='2' stitchTiles='stitch'/><feColorMatrix values='0 0 0 0 0.35  0 0 0 0 0.30  0 0 0 0 0.20  0 0 0 0.045 0'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>");
  color: var(--ink);
}
[data-testid="stHeader"] { background: transparent; }
#MainMenu, footer, .stDeployButton { visibility: hidden; }
.block-container { max-width: 1280px; padding-top: 2.2rem; padding-bottom: 4rem; }

/* ---------- type ---------- */
.stApp, .stApp p, .stApp li, .stApp label, .stApp input, .stApp textarea,
.stApp button, .stApp td, .stApp th, .stApp [data-testid="stCaptionContainer"] {
  font-family: var(--sans);
}
.stApp p, .stApp li { color: var(--ink); }
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5 {
  font-family: var(--serif);
  color: var(--ink);
  font-weight: 600;
  letter-spacing: -0.005em;
}
.stApp h3 { font-size: 1.45rem; padding: 0.4rem 0 0.3rem; }
.stApp h4 {
  font-size: 1.12rem;
  margin-top: 1.1rem;
  padding: 0.2rem 0 0.4rem;
  border-bottom: 1px solid var(--line);
}
.stApp [data-testid="stCaptionContainer"] { color: var(--ink-3); }
.stApp pre, .stApp pre code { font-family: var(--mono); }
.stApp code {
  font-family: var(--mono);
  font-size: 0.86em;
  background: var(--surface-2);
  color: var(--primary);
  border: 1px solid var(--line-soft);
  border-radius: 4px;
  padding: 1px 5px;
}
.stApp hr { border-color: var(--line); }
.stApp a { color: var(--primary); }

/* ---------- tabs: quiet underline style ---------- */
.stTabs [data-baseweb="tab-list"] {
  gap: 4px;
  border-bottom: 1px solid var(--line);
  background: transparent;
}
.stTabs button[data-baseweb="tab"] {
  background: transparent;
  height: 2.7rem;
  padding: 0 1rem;
  border-radius: 0;
}
.stTabs button[data-baseweb="tab"] p {
  font-size: 0.92rem;
  font-weight: 500;
  color: var(--ink-3);
}
.stTabs button[data-baseweb="tab"]:hover p { color: var(--ink); }
.stTabs button[data-baseweb="tab"][aria-selected="true"] p { color: var(--ink); font-weight: 600; }
.stTabs [data-baseweb="tab-highlight"] { background-color: var(--primary); height: 2px; }
.stTabs [data-baseweb="tab-border"] { display: none; }

/* ---------- buttons ---------- */
.stButton > button, .stDownloadButton > button {
  border-radius: 6px;
  font-weight: 500;
  font-size: 0.9rem;
  border: 1px solid var(--line);
  background: var(--surface);
  color: var(--ink);
  box-shadow: 0 1px 0 rgba(30, 38, 34, 0.05);
  transition: border-color 0.12s ease, background 0.12s ease;
}
.stButton > button:hover, .stDownloadButton > button:hover {
  border-color: var(--primary);
  color: var(--primary);
  background: var(--surface);
}
.stButton > button[kind="primary"],
.stButton > button[data-testid="stBaseButton-primary"] {
  background: var(--primary);
  border-color: var(--primary);
  color: #ffffff;
  font-weight: 600;
}
.stButton > button[kind="primary"]:hover,
.stButton > button[data-testid="stBaseButton-primary"]:hover {
  background: var(--primary-600);
  border-color: var(--primary-600);
  color: #ffffff;
}
.stButton > button:focus-visible { outline: 2px solid var(--ochre); outline-offset: 2px; }

/* ---------- inputs ---------- */
[data-testid="stWidgetLabel"] p {
  font-size: 0.82rem;
  font-weight: 500;
  color: var(--ink-2);
}
div[data-baseweb="input"] > div,
div[data-baseweb="select"] > div,
div[data-baseweb="textarea"],
[data-testid="stNumberInput"] div[data-baseweb="input"] {
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 6px;
  box-shadow: none;
}
div[data-baseweb="input"]:focus-within > div,
div[data-baseweb="select"]:focus-within > div,
div[data-baseweb="textarea"]:focus-within {
  border-color: var(--primary);
  box-shadow: 0 0 0 1px var(--primary);
}
.stApp input, .stApp textarea { color: var(--ink); }
div[data-baseweb="popover"] ul { background: var(--surface); }

/* ---------- metrics, expanders, alerts ---------- */
[data-testid="stMetric"] {
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 12px 16px;
}
[data-testid="stMetricLabel"] p { font-size: 0.78rem; color: var(--ink-3); font-weight: 500; }
[data-testid="stMetricValue"] {
  font-family: var(--serif);
  font-weight: 600;
  font-size: 1.5rem;
  color: var(--ink);
}
[data-testid="stExpander"] {
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 8px;
}
[data-testid="stExpander"] summary p { font-weight: 500; font-size: 0.92rem; }
[data-testid="stAlert"] {
  background: var(--surface-2);
  border: 1px solid var(--line);
  border-left: 3px solid var(--slate);
  border-radius: 8px;
  color: var(--ink);
}
[data-testid="stDataFrame"] {
  border: 1px solid var(--line);
  border-radius: 8px;
  overflow: hidden;
}
.stApp iframe { border-radius: 10px; border: 1px solid var(--line); }

/* ---------- masthead ---------- */
.mast {
  display: flex; justify-content: space-between; align-items: flex-end;
  flex-wrap: wrap; gap: 20px;
  padding: 2px 0 16px; margin-bottom: 18px;
  border-bottom: 3px double var(--ink);
}
.mast-eyebrow {
  font: 500 11.5px/1 var(--mono);
  letter-spacing: 0.06em; text-transform: uppercase;
  color: var(--brick); margin-bottom: 10px;
}
.mast h1 {
  font-family: var(--serif); font-weight: 600;
  font-size: 2.15rem; line-height: 1.1; margin: 0; padding: 0;
  color: var(--ink);
}
.mast p { margin: 8px 0 0; color: var(--ink-2); font-size: 0.97rem; max-width: 64ch; line-height: 1.5; }
.mast-meta { font: 400 12px/1.7 var(--mono); color: var(--ink-3); text-align: right; }
.mast-meta .dot {
  display: inline-block; width: 7px; height: 7px; border-radius: 50%;
  background: var(--ok); margin-right: 7px; vertical-align: 1px;
}

/* ---------- pipeline strip ---------- */
.pipe {
  display: grid; grid-template-columns: repeat(4, 1fr);
  background: var(--surface); border: 1px solid var(--line);
  border-radius: 8px; overflow: hidden; margin: 6px 0 20px;
}
.pipe-step { padding: 14px 16px 14px; border-right: 1px solid var(--line); min-width: 0; }
.pipe-step:last-child { border-right: none; }
.pipe-head { display: flex; align-items: center; gap: 9px; margin-bottom: 7px; }
.pipe-num {
  width: 22px; height: 22px; border-radius: 50%;
  display: inline-flex; align-items: center; justify-content: center;
  font: 600 11.5px var(--sans); color: #fff; background: var(--ink-3); flex-shrink: 0;
}
.pipe-label { font-size: 0.78rem; font-weight: 600; color: var(--ink-2); }
.pipe-val { font-family: var(--serif); font-size: 1.02rem; font-weight: 600; color: var(--ink); line-height: 1.3; word-break: break-word; }
.pipe-step.ok .pipe-num { background: var(--ok); }
.pipe-step.bad .pipe-num { background: var(--brick); }
.pipe-step.idle .pipe-val { color: var(--ink-3); font-weight: 500; }
@media (max-width: 900px) {
  .pipe { grid-template-columns: repeat(2, 1fr); }
  .pipe-step:nth-child(2) { border-right: none; }
  .pipe-step:nth-child(-n+2) { border-bottom: 1px solid var(--line); }
}

/* ---------- KPI cards ---------- */
.kpi {
  background: var(--surface); border: 1px solid var(--line);
  border-top: 3px solid var(--ink-3); border-radius: 8px; padding: 13px 16px 14px;
}
.kpi.tone-ok { border-top-color: var(--ok); }
.kpi.tone-bad { border-top-color: var(--brick); }
.kpi.tone-warn { border-top-color: var(--ochre); }
.kpi.tone-info { border-top-color: var(--slate); }
.kpi-t { font-size: 0.78rem; font-weight: 500; color: var(--ink-3); }
.kpi-n { font-family: var(--serif); font-size: 2.05rem; font-weight: 600; line-height: 1.1; color: var(--ink); margin-top: 5px; }
.kpi-s { font-size: 0.78rem; color: var(--ink-3); margin-top: 3px; }

/* ---------- status pills / badges ---------- */
.pill, .m2-badge {
  display: inline-block; font: 600 11px/1 var(--sans);
  letter-spacing: 0.05em; text-transform: uppercase;
  padding: 5px 10px; border-radius: 4px; border: 1px solid var(--line);
  background: var(--surface-2); color: var(--ink-2);
}
.pill-ok, .m2-badge-pass { background: var(--ok-100); color: var(--ok); border-color: #bfe0cd; }
.pill-bad, .m2-badge-fail { background: var(--brick-100); color: var(--brick); border-color: #e1bbab; }
.pill-warn, .m2-badge-warn { background: var(--ochre-100); color: #7d5712; border-color: #e3cd9a; }
.pill-success { background: var(--ok-100); color: var(--ok); border-color: #bfe0cd; }
.pill-danger { background: var(--brick-100); color: var(--brick); border-color: #e1bbab; }
.pill-warning { background: var(--ochre-100); color: #7d5712; border-color: #e3cd9a; }
.pill-info { background: var(--slate-100); color: var(--slate); border-color: #bccfda; }
.pill-wrap { text-align: right; padding-top: 0.7rem; }

/* ---------- pipeline trace chips (render_pipeline_trace) ---------- */
.pipeline-strip { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin: 10px 0 16px; }
.pipeline-chip {
  background: var(--surface); border: 1px solid var(--line); color: var(--ink);
  padding: 5px 12px; border-radius: 4px; font-size: 0.8rem; font-weight: 500;
}
.pipeline-arrow { color: var(--brick); font-weight: 600; }

/* ---------- generic card ---------- */
.glass-card {
  background: var(--surface); border: 1px solid var(--line); border-radius: 8px;
  padding: 16px 20px; margin-bottom: 14px;
}

/* ---------- logic gatekeeper cards ---------- */
.m2-card {
  background: var(--surface); border: 1px solid var(--line);
  border-left: 4px solid var(--ink-3); border-radius: 8px;
  padding: 14px 18px; margin-bottom: 12px;
}
.m2-card-pass { border-left-color: var(--ok); }
.m2-card-fail { border-left-color: var(--brick); }
.m2-card-warn { border-left-color: var(--ochre); }
.m2-card-head { display: flex; justify-content: space-between; align-items: center; gap: 10px; margin-bottom: 6px; }
.m2-title { font-family: var(--serif); font-size: 1.05rem; font-weight: 600; color: var(--ink); }
.m2-reason { font-size: 0.92rem; color: var(--ink-2); line-height: 1.5; }

.m2-trace-box {
  background: var(--surface-2); border: 1px solid var(--line); border-radius: 8px;
  padding: 12px 16px; font: 400 12.5px/1.7 var(--mono); color: var(--ink);
}
.m2-tag-given, .m2-tag-rule, .m2-tag-missing {
  font: 500 10.5px var(--mono); padding: 1px 6px; border-radius: 3px; letter-spacing: 0.03em;
}
.m2-tag-given { background: var(--ok-100); color: var(--ok); }
.m2-tag-rule { background: var(--slate-100); color: var(--slate); }
.m2-tag-missing { background: var(--brick-100); color: var(--brick); }

/* ---------- CSP timetable ---------- */
.m2-matrix-wrap {
  overflow-x: auto; border-radius: 8px; border: 1px solid var(--line);
  background: var(--surface); margin: 10px 0 16px;
}
.m2-matrix { width: 100%; border-collapse: collapse; font-size: 0.86rem; color: var(--ink); }
.m2-matrix th {
  background: var(--surface-2); color: var(--ink-2); font-weight: 600; font-size: 0.78rem;
  text-align: center; padding: 11px 10px;
  border-bottom: 1px solid var(--line); border-right: 1px solid var(--line-soft);
}
.m2-matrix th:first-child { text-align: left; padding-left: 14px; }
.m2-matrix td {
  padding: 9px 10px; text-align: center; vertical-align: middle; color: var(--ink);
  border-bottom: 1px solid var(--line-soft); border-right: 1px solid var(--line-soft);
}
.m2-matrix tr:last-child td { border-bottom: none; }
.m2-matrix td:last-child, .m2-matrix th:last-child { border-right: none; }
.m2-room-cell {
  text-align: left !important; padding-left: 14px !important; font-weight: 600;
  background: var(--surface-2); white-space: nowrap;
}
.m2-slot-target {
  background: var(--primary-100); border: 1px solid var(--primary); border-radius: 6px;
  padding: 6px 8px; font-weight: 600; color: var(--primary);
}
.m2-slot-busy {
  background: var(--surface-2); border: 1px solid var(--line); border-radius: 6px;
  padding: 6px 8px; font-weight: 500; color: var(--ink-2);
}
.m2-slot-free { color: var(--ink-3); font-size: 0.78rem; font-style: italic; }
.m2-slot-sub { display: block; font-size: 10.5px; font-weight: 500; color: var(--primary); margin-top: 2px; }

/* ---------- rule inspector ---------- */
.m2-rule-card {
  background: var(--surface); border: 1px solid var(--line); border-radius: 8px;
  padding: 11px 14px; margin-bottom: 10px;
}
.m2-rule-off { opacity: 0.55; border-style: dashed; }
.m2-rule-note { font-size: 0.76rem; color: var(--ink-3); }
.m2-logic-line {
  font: 400 12.5px/1.6 var(--mono); color: var(--ink);
  background: var(--surface-2); padding: 7px 10px; border-radius: 6px; margin-top: 6px;
  border: 1px solid var(--line-soft);
}
.m2-kw { color: var(--primary); font-weight: 600; }
.m2-arrow { color: var(--brick); font-weight: 600; padding: 0 6px; }
.m2-pill-wrap { display: flex; flex-wrap: wrap; gap: 7px; margin-top: 6px; }
.m2-fact-pill, .m2-derived-pill {
  font: 400 12px var(--mono); padding: 4px 10px; border-radius: 4px;
  border: 1px solid var(--line); background: var(--surface); color: var(--ink);
}
.m2-derived-pill { background: var(--primary-100); border-color: #c3cdf3; color: var(--primary); }
.m2-derived-pill strong { color: var(--slate); }

/* ---------- chrome clean-up & widget fixes ---------- */
[data-testid="stDecoration"], [data-testid="stHeaderActionElements"],
[data-testid="stAppDeployButton"], .stDeployButton { display: none !important; }
.stTabs button[data-baseweb="tab"]:focus,
.stTabs button[data-baseweb="tab"]:focus-visible,
.stTabs button[data-baseweb="tab"]:active { outline: none !important; box-shadow: none !important; background: transparent !important; }
.stButton > button p, .stDownloadButton > button p { color: inherit; }
.stButton > button[kind="primary"] p,
.stButton > button[data-testid="stBaseButton-primary"] p { color: #ffffff !important; }
[data-baseweb="select"] > div, div[data-baseweb="textarea"], div[data-baseweb="input"] > div {
  background-color: var(--surface) !important; border-radius: 8px !important;
}
[data-testid="stAlert"], [data-testid="stAlertContainer"] { background: var(--surface-2) !important; color: var(--ink) !important; }
[data-testid="stVerticalBlockBorderWrapper"] { border-color: var(--line) !important; border-radius: 10px; }
"""


def apply_custom_theme():
    """Emit the stylesheet. Call once at the top of every script run."""
    st.markdown("<style>" + _CSS + "</style>", unsafe_allow_html=True)


def render_hero_header(
    title,
    subtitle="",
    badge="SMART CAMPUS AI · DECISION & AUTOMATION ENGINE",
    meta=None,
    eyebrow=None,
):
    """Editorial masthead: eyebrow (formerly `badge`), serif title, summary, meta on the right."""
    eyebrow = eyebrow or badge
    eyebrow_html = f'<div class="mast-eyebrow">{html.escape(eyebrow)}</div>' if eyebrow else ""
    meta_html = ""
    if meta:
        lines = []
        for i, line in enumerate(meta):
            dot = '<span class="dot"></span>' if i == 0 else ""
            lines.append(f"<div>{dot}{html.escape(line)}</div>")
        meta_html = '<div class="mast-meta">' + "".join(lines) + "</div>"
    st.markdown(
        '<div class="mast"><div>'
        + eyebrow_html
        + f"<h1>{html.escape(title)}</h1>"
        + (f"<p>{html.escape(subtitle)}</p>" if subtitle else "")
        + "</div>"
        + meta_html
        + "</div>",
        unsafe_allow_html=True,
    )


# Checked in this order, so "not eligible" is caught before "eligible".
_STATUS_KEYWORDS = [
    ("pill-danger", ("rejected", "failed", "error", "denied", "blocked", "not eligible", "urgent")),
    ("pill-warning", ("conflict", "partial", "incomplete", "pending", "normal", "high")),
    ("pill-success", ("completed", "approved", "allowed", "eligible", "assigned", "passed", "granted", "low")),
]


def render_status_pill(status_text):
    """Small rectangular status stamp, right-aligned."""
    lower = str(status_text).lower()
    css_class = "pill-info"
    for cls, words in _STATUS_KEYWORDS:
        if any(w in lower for w in words):
            css_class = cls
            break
    st.markdown(
        f'<div class="pill-wrap"><span class="pill {css_class}">{html.escape(str(status_text))}</span></div>',
        unsafe_allow_html=True,
    )


def render_pipeline_trace(modules_executed):
    """Displays the active AI pipeline path as connected step chips."""
    if not modules_executed:
        return
    parts = []
    for idx, mod in enumerate(modules_executed):
        parts.append(f'<span class="pipeline-chip">{html.escape(str(mod))}</span>')
        if idx < len(modules_executed) - 1:
            parts.append('<span class="pipeline-arrow">→</span>')
    st.markdown(f'<div class="pipeline-strip">{"".join(parts)}</div>', unsafe_allow_html=True)


def pipeline_html(steps):
    """steps: list of (label, value, state) with state in ok / bad / idle."""
    cells = []
    for idx, (label, value, state) in enumerate(steps, start=1):
        cells.append(
            f'<div class="pipe-step {state}"><div class="pipe-head">'
            f'<span class="pipe-num">{idx}</span><span class="pipe-label">{html.escape(label)}</span></div>'
            f'<div class="pipe-val">{html.escape(value)}</div></div>'
        )
    return '<div class="pipe">' + "".join(cells) + "</div>"


def kpi_html(title, value, sub="", tone=""):
    tone_cls = f" tone-{tone}" if tone else ""
    return (
        f'<div class="kpi{tone_cls}"><div class="kpi-t">{html.escape(str(title))}</div>'
        f'<div class="kpi-n">{html.escape(str(value))}</div>'
        f'<div class="kpi-s">{html.escape(str(sub))}</div></div>'
    )


def style_chart(chart):
    """Apply the paper/ink look to an Altair chart (use with theme=None)."""
    p = PALETTE
    return (
        chart.configure(background="transparent", font="IBM Plex Sans")
        .configure_view(strokeWidth=0)
        .configure_axis(
            labelColor=p["ink_2"], titleColor=p["ink_2"], labelFontSize=11, titleFontSize=11,
            gridColor="#ebe8de", domainColor=p["line"], tickColor=p["line"],
        )
        .configure_legend(labelColor=p["ink_2"], titleColor=p["ink_2"], labelFontSize=11, titleFontSize=11)
    )
