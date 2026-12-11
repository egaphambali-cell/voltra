import base64
import calendar
import datetime as dt
import html as _html
import json
import math
from pathlib import Path

import pandas as pd
import streamlit as st

from database import delete_program, get_program, init_db, list_programs, save_program
from generator import DailyQuotaExceeded, generate_program
from validator import LEVEL_WEEKLY_MUSCLE_CAP

BASE_DIR = Path(__file__).parent
ASSETS_DIR = BASE_DIR / "assets"
LOGO_NAMES = ["logo.png", "logo.svg", "logo.jpg", "logo.jpeg", "logo.webp"]


def find_logo():
    for name in LOGO_NAMES:
        path = ASSETS_DIR / name
        if path.exists():
            return path
    return None


_LOGO = find_logo()
st.set_page_config(page_title="Voltra · AI generated gym programs", page_icon=str(_LOGO) if _LOGO else ":material/fitness_center:", layout="wide")
init_db()

LEVELS = ["Beginner", "Intermediate", "Advanced"]
GOALS = ["Build muscle", "Lose fat", "Strength"]
EQUIPMENT = ["Full gym", "Dumbbells only", "No equipment"]

LIME, BLUE, ORANGE = "#C8F53C", "#4F63F0", "#F5A04B"
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
SCHEDULES = {2: [0, 3], 3: [0, 2, 4], 4: [0, 1, 3, 4], 5: [0, 1, 3, 4, 5], 6: [0, 1, 2, 3, 4, 5]}
MAX_HISTORY_IN_RAIL = 8
# icon shown in the sidebar for each saved program, based on its goal
GOAL_ICONS = {
    "Build muscle": ":material/fitness_center:",
    "Lose fat": ":material/local_fire_department:",
    "Strength": ":material/bolt:",
}
DEFAULT_HISTORY_ICON = ":material/history:"
TILES_PER_ROW = 4
EASE = "cubic-bezier(.22,1,.36,1)"
SPRING = "cubic-bezier(.34,1.56,.64,1)"

CSS = """
<style>
/* ---------- base ---------- */
.block-container {padding-top: 0 !important; max-width: 1360px;}
#MainMenu, footer {visibility: hidden;}
header[data-testid="stHeader"], [data-testid="stDecoration"] {display: none !important;}
[data-testid="stMain"] {overflow-x: hidden;}

/* ---------- sticky head bar (stays on top while scrolling) ---------- */
[data-testid="stLayoutWrapper"]:has(> .st-key-headbar) {position: sticky; top: 0; z-index: 999; margin-top: -1rem;}
.st-key-headbar {position: relative; isolation: isolate; padding: 0.95rem 0 0.85rem 0; margin-bottom: 1.2rem;}
.st-key-headbar::before {content: ""; position: absolute; top: 0; bottom: 0; left: -100vw; right: -100vw; z-index: -1;
                         background: rgba(22,22,24,0.97); backdrop-filter: blur(14px);
                         border-bottom: 1px solid #26262A;}
.st-key-headbar [data-testid="stHorizontalBlock"] {align-items: center;}
.st-key-headbar [data-testid="stMarkdown"], .st-key-headbar [data-testid="stMarkdownContainer"],
.st-key-headbar [data-testid="stElementContainer"] {margin-bottom: 0 !important;}
.brand-name {font-size: 1.5rem; font-weight: 800; letter-spacing: -0.5px; line-height: 1.1; margin: 0;}
.brand-sub {color: #8D8D94; font-size: 0.74rem; margin-top: 2px; letter-spacing: 0.2px;}
h4 {padding: 0 0 0.4rem 0;}
/* do not dim the page while Streamlit reruns: keeps interactions smooth */
[data-stale="true"], .stale-element {opacity: 1 !important; transition: none !important;}
/* smooth press / hover feedback on every button */
.stApp button {transition: transform .22s __SPRING__, background-color .25s ease, color .25s ease,
                           box-shadow .25s ease, filter .2s ease, border-color .25s ease;}
.stApp button:active {transform: scale(.95);}

/* ---------- top bar ---------- */
.hello h1 {font-size: 1.7rem; font-weight: 700; margin: 0; padding: 0;}
.hello p {color: #8D8D94; margin: 0.15rem 0 0 0; font-size: 0.9rem;}
.hero .eyebrow {color: __LIME__; font-size: 0.72rem; font-weight: 700; letter-spacing: 1.6px; text-transform: uppercase;}
.hero h1 {font-size: 1.9rem; font-weight: 800; margin: 0.15rem 0 0.7rem 0; padding: 0; letter-spacing: -0.4px;}
.hero .chips {display: flex; flex-wrap: wrap; gap: 8px; align-items: center;}
.hero .tag {background: #2B2B2E; border: 1px solid #3D3D41; border-radius: 999px; padding: 6px 16px;
            font-size: 0.85rem; font-weight: 600; transition: transform .2s __SPRING__, border-color .2s ease;}
.hero .tag:hover {transform: translateY(-2px); border-color: __LIME__;}
.hero .tag.warn {border-color: __ORANGE__; color: __ORANGE__;}
.hero .sub {color: #8D8D94; font-size: 0.88rem; margin-top: 0.8rem; max-width: 880px;}
.st-key-new_btn button {background: __BLUE__; color: #fff; border: none; border-radius: 999px;
                        font-weight: 600; min-height: 2.7rem;}
.st-key-new_btn button:hover {filter: brightness(1.12); color: #fff; transform: translateY(-2px);
                              box-shadow: 0 8px 20px rgba(79,99,240,.35);}

/* ---------- profile card (home only) ---------- */
.st-key-profile_bar {padding: 1.5rem 1.9rem 1.2rem 1.9rem; margin: 0.9rem 0 0 0;}
.st-key-profile_bar > div {gap: 1rem;}
.pb-head h4 {margin: 0; padding: 0; font-size: 1.1rem; font-weight: 700;}
.pb-head p {margin: 0.2rem 0 0.6rem 0; color: #8D8D94; font-size: 0.85rem;}
.st-key-profile_bar button {min-height: 2.7rem;}
.st-key-profile_bar [data-testid="stCaptionContainer"] {margin-top: 0.2rem;}

/* ---------- cards ---------- */
.card {background: #2B2B2E; border-radius: 22px; padding: 20px 22px; transition: transform .3s __EASE__, box-shadow .3s __EASE__;}
.card:hover {box-shadow: 0 10px 28px rgba(0,0,0,.28);}
.card.blue {background: __BLUE__;}
.card h4 {margin: 0 0 0.9rem 0; padding: 0; font-size: 1rem; font-weight: 600;}
.card-head {display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.9rem;}
.card-head h4 {margin: 0;}
.muted {color: #8D8D94; font-size: 0.8rem;}
.grid-top {display: grid; grid-template-columns: 2.1fr 1fr; gap: 1rem; margin: 1.2rem 0 1rem 0;}
.grid-top .card {display: flex; flex-direction: column;}
.stack {display: flex; flex-direction: column; gap: 1rem;}
div[data-testid="stVerticalBlockBorderWrapper"] {background: #2B2B2E; border: none; border-radius: 22px;}
button[data-testid="stBaseButton-primaryFormSubmit"] {color: #111 !important; font-weight: 700;}
button[data-testid="stBaseButton-primaryFormSubmit"]:hover {transform: translateY(-2px); box-shadow: 0 8px 20px rgba(200,245,60,.25);}

/* ---------- stat tiles (hover + tooltips) ---------- */
.stats {display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; flex: 1;}
.stat {background: #232326; border-radius: 16px; padding: 16px 16px 14px 16px; display: flex; flex-direction: column;
       transition: transform .3s __SPRING__, box-shadow .3s ease, background-color .3s ease;}
.stat:hover {transform: translateY(-4px); background: #28282C; box-shadow: 0 12px 26px rgba(0,0,0,.35);}
.stat .spark {flex: 1; display: flex; align-items: center;}
.stat .num {font-size: 2.1rem; font-weight: 700; line-height: 1.1; margin-top: 4px;}
.stat .lbl {font-size: 0.88rem; font-weight: 600; margin-bottom: 4px;}
.stat .foot {display: flex; justify-content: space-between; font-size: 0.75rem; color: #8D8D94; margin-top: 6px;}
.stat .foot b {color: #F2F2F3; font-weight: 600;}
.hit {fill: transparent; cursor: pointer; transition: fill .15s ease;}
.hit:hover {fill: rgba(255,255,255,0.35);}

/* ---------- calendar ---------- */
.month {background: rgba(0,0,0,0.18); border-radius: 999px; padding: 3px 12px; font-size: 0.75rem;}
.cal {display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 7px; text-align: center; justify-items: center;}
.cw {font-size: 0.62rem; font-weight: 700; opacity: 0.85; margin-bottom: 2px;}
.cd {width: 100%; max-width: 38px; aspect-ratio: 1 / 1; border-radius: 50%; background: #161618; color: #F2F2F3;
     display: flex; align-items: center; justify-content: center; font-size: 0.72rem; font-weight: 600;
     transition: transform .2s __SPRING__, background-color .2s ease;}
.cd:hover {transform: scale(1.18);}
.cd.out {background: transparent; border: 1px dashed rgba(255,255,255,0.55); color: rgba(255,255,255,0.45);}
.cd.plan {background: __LIME__; color: #111; font-weight: 800; cursor: pointer;}
.cd.today {box-shadow: 0 0 0 2px #fff;}
.legend {font-size: 0.72rem; margin-top: 14px; opacity: 0.9;}

/* ---------- bars / ring ---------- */
.bar-row {margin-bottom: 12px; border-radius: 8px; transition: background-color .2s ease, transform .2s ease;}
.bar-row:hover {transform: translateX(3px);}
.bar-row:last-child {margin-bottom: 0;}
.bar-row .top {display: flex; justify-content: space-between; font-size: 0.82rem; margin-bottom: 5px;}
.bar {height: 9px; background: #3D3D41; border-radius: 999px; overflow: hidden;}
.bar.big {height: 14px;}
.bar > span {display: block; height: 100%; border-radius: 999px; transition: width .6s __EASE__;}
.ring-wrap {display: flex; align-items: center; justify-content: space-between; gap: 12px;}
.ring-wrap svg circle {transition: stroke-dasharray .6s __EASE__;}
.chip {display: inline-block; background: #3D3D41; border-radius: 999px; padding: 4px 12px;
       font-size: 0.75rem; margin: 0 6px 6px 0;}

/* ---------- session tiles (real buttons) ---------- */
.st-key-tiles button {min-height: 112px; height: 100%; border-radius: 18px; background: #3A3A3E; border: none;
    padding: 14px 16px; justify-content: flex-start; align-items: flex-start; text-align: left; color: #F2F2F3;}
.st-key-tiles button:hover {filter: brightness(1.15); color: #F2F2F3; transform: translateY(-3px);
    box-shadow: 0 10px 24px rgba(0,0,0,.35);}
.st-key-tiles button > div {width: 100%; display: flex; justify-content: flex-start;}
.st-key-tiles button span, .st-key-tiles button [data-testid="stMarkdownContainer"] {width: 100%; text-align: left;}
.st-key-tiles button p {text-align: left; margin: 0; line-height: 1.4; font-size: 0.85rem;}
.st-key-tiles button p strong {font-size: 1rem;}
.st-key-tiles button[data-testid="stBaseButton-primary"] {background: __BLUE__; color: #fff;}
.st-key-tile_add button {background: transparent !important; border: 1.5px dashed rgba(200,245,60,0.65) !important;
    color: __LIME__ !important; align-items: center; justify-content: center; text-align: center;}
.st-key-tile_add button > div {justify-content: center;}
.st-key-tile_add button span, .st-key-tile_add button [data-testid="stMarkdownContainer"], .st-key-tile_add button p {text-align: center;}
.day-tile {background: __BLUE__; border-radius: 18px; padding: 16px 18px; margin: 0.6rem 0 0.9rem 0;}
.day-tile .row {display: flex; justify-content: space-between; align-items: center;}
.day-tile .t {font-size: 1.05rem; font-weight: 700;}
.day-tile .s {font-size: 0.82rem; opacity: 0.9; margin-top: 2px;}
.day-tile .pct {font-size: 1.4rem; font-weight: 800;}
.day-tile .bar {background: rgba(0,0,0,0.25); margin-top: 12px; height: 8px;}
.day-tile .bar > span {background: __LIME__;}
.st-key-session_actions button {min-height: 2.3rem; font-size: 0.8rem; border-radius: 999px;}

/* ---------- delete buttons + saved programs list ---------- */
.saved-t {font-weight: 600; font-size: 0.95rem;}
.saved-s {color: #8D8D94; font-size: 0.78rem; margin-top: 2px;}
.st-key-delete_btn button:hover, [class*="st-key-del_"] button:hover {color: #FF6B6B; border-color: #FF6B6B;}
.st-key-confirm_delete_btn button {background: #E5484D !important; color: #fff !important; border: none !important;}
.st-key-confirm_delete_btn button:hover {filter: brightness(1.12);}

/* ---------- exercise checklist rows ---------- */
[class*="st-key-exrow_"] [data-testid="stMarkdown"], [class*="st-key-exrow_"] [data-testid="stMarkdownContainer"],
[class*="st-key-exrow_"] [data-testid="stElementContainer"] {margin-bottom: 0 !important; padding-bottom: 0 !important;}
[class*="st-key-exrow_"] {background: #232326; border-radius: 16px; padding: 12px 16px; margin-bottom: -8px;
    transition: background-color .25s ease, transform .25s __EASE__, box-shadow .25s ease;}
[class*="st-key-exrow_"]:hover {background: #2C2C30; transform: translateX(4px); box-shadow: 0 6px 16px rgba(0,0,0,.25);}
.ex {display: grid; grid-template-columns: minmax(0, 1fr) 112px 84px 84px; gap: 14px; align-items: center; min-height: 44px;
     transition: opacity .3s ease;}
.ex-name {font-weight: 600; font-size: 0.95rem; transition: color .3s ease;}
.ex-note {color: #8D8D94; font-size: 0.78rem; margin-top: 2px;}
.ex-chip {background: #3D3D41; border-radius: 999px; padding: 3px 12px; font-size: 0.72rem; white-space: nowrap; justify-self: start;}
.ex-sets {font-size: 0.9rem; white-space: nowrap;}
.ex-sets b {font-size: 1.05rem;}
.ex-rest {color: #8D8D94; font-size: 0.78rem; white-space: nowrap; text-align: right;}
.ex.done {opacity: 0.5;}
.ex.done .ex-name {text-decoration: line-through; color: __LIME__;}

/* ---------- SIDEBAR: logo on top, pill of round buttons below ---------- */
section[data-testid="stSidebar"] {width: 104px !important; min-width: 104px !important;
                                  background: #161618; border-right: none;}
section[data-testid="stSidebar"] > div:first-child {width: 104px !important; background: #161618; padding: 0 !important;}
[data-testid="stSidebarHeader"], [data-testid="stSidebarCollapseButton"],
[data-testid="stSidebarCollapsedControl"] {display: none !important;}
[data-testid="stSidebarUserContent"] {padding: 0 !important; margin: 0 0.7rem;}
section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {gap: 0.9rem; align-items: center;}
section[data-testid="stSidebar"] [data-testid="stElementContainer"] {width: auto; display: flex; justify-content: center;}
.logo {display: flex; justify-content: center; align-items: center; margin: 1.5rem 0 1.1rem 0;}
.logo img {width: 54px; height: 54px; object-fit: contain; transition: transform .35s __SPRING__, filter .3s ease;}
.logo img:hover {transform: scale(1.12) rotate(-5deg); filter: drop-shadow(0 4px 10px rgba(200,245,60,.35));}
.logo .fallback {font-size: 2rem; font-weight: 900; letter-spacing: -1px;}
.st-key-rail_pill {background: #232326; border-radius: 44px; padding: 1.1rem 0 1.1rem 0; width: 100%;
                   display: flex; flex-direction: column; align-items: center; gap: 0.9rem;}
.st-key-rail_pill [data-testid="stElementContainer"] {width: auto;}
section[data-testid="stSidebar"] button {
    width: 48px !important; height: 48px !important; min-height: 48px !important; padding: 0 !important;
    border-radius: 50% !important; background: #2F2F33 !important; border: none !important; box-shadow: none !important;
    color: #9A9AA2 !important; font-size: 0.72rem; font-weight: 700; white-space: nowrap;
    display: flex; align-items: center; justify-content: center;}
section[data-testid="stSidebar"] button:hover {background: #45454B !important; color: #fff !important;
    transform: translateY(-2px) scale(1.1); box-shadow: 0 8px 18px rgba(0,0,0,.4) !important;}
section[data-testid="stSidebar"] button:active {transform: scale(.9);}
section[data-testid="stSidebar"] button[data-testid="stBaseButton-primary"] {
    background: __LIME__ !important; color: #111 !important; box-shadow: 0 0 0 5px rgba(200,245,60,.16) !important;}
section[data-testid="stSidebar"] button span[data-testid="stIconMaterial"] {font-size: 1.4rem;}
section[data-testid="stSidebar"] button p {margin: 0; font-size: 0.72rem;}
</style>
"""

st.markdown(
    CSS.replace("__LIME__", LIME).replace("__BLUE__", BLUE).replace("__ORANGE__", ORANGE)
       .replace("__EASE__", EASE).replace("__SPRING__", SPRING),
    unsafe_allow_html=True,
)


def html(markup):
    """Render HTML without markdown treating indentation as code blocks."""
    st.markdown(" ".join(markup.split()), unsafe_allow_html=True)


def esc(value):
    return _html.escape(str(value))


@st.cache_resource
def logo_html():
    path = find_logo()
    if path is None:
        return '<div class="logo"><span class="fallback">H</span></div>'
    mime = {".png": "image/png", ".svg": "image/svg+xml", ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg", ".webp": "image/webp"}[path.suffix.lower()]
    data = base64.b64encode(path.read_bytes()).decode()
    return f'<div class="logo"><img src="data:{mime};base64,{data}" alt="logo"></div>'


# ---------- svg helpers ----------
def sparkline(values, color, labels, unit="", w=120, h=72):
    """Smooth area chart; hovering a point shows a tooltip (SVG <title>)."""
    values, labels = list(values), list(labels)
    if len(values) == 1:
        values, labels = values * 2, labels * 2
    n = len(values)
    pad_x, pad_top, pad_bot = 12, 26, 8
    lo, hi = min(values), max(values)
    pts = []
    for i, v in enumerate(values):
        x = pad_x + i * (w - 2 * pad_x) / (n - 1)
        y = (pad_top + h - pad_bot) / 2 if hi == lo else pad_top + (h - pad_top - pad_bot) * (1 - (v - lo) / (hi - lo))
        pts.append((x, y))
    path = f"M {pts[0][0]:.1f} {pts[0][1]:.1f}"
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        mx = (x0 + x1) / 2
        path += f" C {mx:.1f} {y0:.1f} {mx:.1f} {y1:.1f} {x1:.1f} {y1:.1f}"
    area = f"{path} L {pts[-1][0]:.1f} {h} L {pts[0][0]:.1f} {h} Z"
    gid = "g" + color[1:]

    peak = values.index(max(values))
    px, py = pts[peak]
    bw, bh = 28, 15
    bx = min(max(px - bw / 2, 1), w - bw - 1)
    by = py - bh - 7
    hits = "".join(
        f'<circle class="hit" cx="{x:.1f}" cy="{y:.1f}" r="8"><title>{esc(lab)}: {v:g}{esc(unit)}</title></circle>'
        for (x, y), v, lab in zip(pts, values, labels)
    )
    return (
        f'<svg viewBox="0 0 {w} {h}" width="100%">'
        f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{color}" stop-opacity="0.35"/>'
        f'<stop offset="1" stop-color="{color}" stop-opacity="0"/></linearGradient></defs>'
        f'<path d="{area}" fill="url(#{gid})"/>'
        f'<path d="{path}" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round"/>'
        f'<line x1="{px:.1f}" y1="{py:.1f}" x2="{px:.1f}" y2="{h}" stroke="{color}" stroke-width="1" '
        f'stroke-dasharray="3 3" opacity="0.8"/>'
        f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.6" fill="{color}"/>'
        f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw}" height="{bh}" rx="7.5" fill="{color}"/>'
        f'<text x="{bx + bw / 2:.1f}" y="{by + 10.5:.1f}" text-anchor="middle" font-size="8.5" '
        f'font-weight="800" fill="#111">{max(values):g}</text>{hits}</svg>'
    )


def ring(fraction, color, center_text, size=96):
    r = 34
    c = 2 * math.pi * r
    return (
        f'<svg viewBox="0 0 90 90" width="{size}" height="{size}">'
        f'<circle cx="45" cy="45" r="{r}" fill="none" stroke="#3D3D41" stroke-width="9"/>'
        f'<circle cx="45" cy="45" r="{r}" fill="none" stroke="{color}" stroke-width="9" stroke-linecap="round" '
        f'stroke-dasharray="{c * fraction:.1f} {c:.1f}" transform="rotate(-90 45 45)"/>'
        f'<text x="45" y="50" text-anchor="middle" font-size="14" font-weight="700" fill="#F2F2F3">{esc(center_text)}</text>'
        "</svg>"
    )


# ---------- data helpers ----------
def per_day_stats(program):
    sets, exercises, rest = [], [], []
    for day in program["days"]:
        exs = day["exercises"]
        sets.append(sum(ex["sets"] for ex in exs))
        exercises.append(len(exs))
        rest.append(round(sum(ex["rest_seconds"] for ex in exs) / max(len(exs), 1)))
    return sets, exercises, rest


def muscle_volume(program):
    volume = {}
    for day in program["days"]:
        for ex in day["exercises"]:
            name = str(ex.get("muscle", "")).strip().title() or "Other"
            volume[name] = volume.get(name, 0) + ex["sets"]
    return dict(sorted(volume.items(), key=lambda kv: kv[1], reverse=True))


def current_rid():
    return str(st.session_state.get("active_id") or "new")


def day_progress(program, rid):
    """Return (done_per_day, total_per_day) from the persistent checklist state."""
    done = st.session_state["done"]
    totals = [len(d["exercises"]) for d in program["days"]]
    dones = [sum(1 for i in range(t) if (rid, di, i) in done) for di, t in enumerate(totals)]
    return dones, totals


def stat_card(label, values, color, day_labels, unit=""):
    total = sum(values) if label != "Avg rest" else round(sum(values) / len(values))
    avg = round(sum(values) / len(values), 1)
    avg = int(avg) if avg == int(avg) else avg
    return (
        f'<div class="stat"><div class="lbl">{label}</div>'
        f'<div class="spark">{sparkline(values, color, day_labels, unit)}</div>'
        f'<div class="num">{total}{unit}</div>'
        f'<div class="foot"><span>Average</span><b>{avg}{unit}</b></div>'
        f'<div class="foot"><span>Peak</span><b>{max(values)}{unit}</b></div></div>'
    )


def calendar_card(slots, program):
    """Month grid like 'Your Active Days'. Hover a lime day to see which session it is."""
    today = dt.date.today()
    weeks = calendar.Calendar(firstweekday=0).monthdatescalendar(today.year, today.month)
    while len(weeks) < 6:
        start = weeks[-1][-1] + dt.timedelta(days=1)
        weeks.append([start + dt.timedelta(days=i) for i in range(7)])
    head = "".join(f'<div class="cw">{w.upper()}</div>' for w in WEEKDAYS)
    body = ""
    for week in weeks:
        for d in week:
            cls, tip = "cd", "Rest day"
            if d.month != today.month:
                cls += " out"
                tip = d.strftime("%d %b")
            elif d.weekday() in slots and d >= today:
                cls += " plan"
                s_idx = slots.index(d.weekday())
                if s_idx < len(program["days"]):
                    sess = program["days"][s_idx]
                    n_sets = sum(ex["sets"] for ex in sess["exercises"])
                    tip = f"{WEEKDAYS[d.weekday()]}: {sess['day']} - {sess['focus']} ({n_sets} sets)"
            if d == today:
                cls += " today"
                tip = "Today" if "plan" not in cls else "Today: " + tip
            body += f'<div class="{cls}" title="{esc(tip)}">{d.day}</div>'
    return (
        f'<div class="card blue"><div class="card-head"><h4>Your Active Days</h4>'
        f'<span class="month">{today.strftime("%B")}</span></div>'
        f'<div class="cal">{head}{body}</div>'
        f'<div class="legend">Lime = suggested training day (hover for the session) · white ring = today</div></div>'
    )


# ---------- state helpers ----------
def reset_view():
    st.session_state["sel_day"] = 0


def set_result(profile, result, program_id=None):
    st.session_state["profile"] = profile
    st.session_state["result"] = result
    st.session_state["active_id"] = program_id
    reset_view()


def load_history(program_id):
    data = get_program(program_id)
    set_result(
        data["profile"],
        {
            "program": data["program"], "valid": bool(data["valid"]), "errors": [],
            "attempts": data["attempts"], "seconds": data["seconds"], "model": data["model"],
        },
        program_id,
    )


def go_home():
    st.session_state.pop("result", None)
    st.session_state["active_id"] = None
    reset_view()


def select_day(i):
    st.session_state["sel_day"] = i


def toggle_done(rid, d, i):
    done = st.session_state["done"]
    if st.session_state[f"cb_{rid}_{d}_{i}"]:
        done.add((rid, d, i))
    else:
        done.discard((rid, d, i))


def complete_day(rid, d, n):
    for i in range(n):
        st.session_state["done"].add((rid, d, i))
        st.session_state[f"cb_{rid}_{d}_{i}"] = True


def reset_progress(rid):
    st.session_state["done"] = {k for k in st.session_state["done"] if k[0] != rid}
    for key in list(st.session_state.keys()):
        if isinstance(key, str) and key.startswith(f"cb_{rid}_"):
            st.session_state[key] = False

def program_label(program_id, profile):
    return f"#{program_id} · {profile.get('level', '')} · {profile.get('goal', '')} · {profile.get('days', '')} days"


def remove_program(program_id):
    delete_program(program_id)
    reset_progress(str(program_id))
    if st.session_state.get("active_id") == program_id:
        go_home()


@st.dialog("Delete this program?")
def confirm_delete_dialog(program_id, label):
    st.write(f"**{label}** will be permanently removed from your history. This cannot be undone.")
    c1, c2 = st.columns(2)
    if c1.button("Cancel", key="cancel_delete_btn", width="stretch"):
        st.rerun()
    if c2.button("Delete", key="confirm_delete_btn", width="stretch"):
        remove_program(program_id)
        st.rerun()


def run_generation(profile, revision=None, previous_program=None):
    with st.spinner("Building your program..."):
        try:
            result = generate_program(profile, revision, previous_program)
        except DailyQuotaExceeded as exc:
            st.warning(str(exc))
            return False
        except Exception as exc:  # network, key, quota errors
            st.error(f"API call failed: {exc}")
            return False
    if result["program"] is None:
        st.error("The model did not return a readable program. Please try again.")
        return False
    new_id = save_program(profile, result["program"], result["valid"], result["attempts"], result["seconds"], result["model"])
    set_result(profile, result, new_id)
    return True


@st.dialog("Request a revision")
def revision_dialog():
    st.caption("Describe what should change and the AI will rebuild the program.")
    revision = st.text_input("What should change?", placeholder="e.g. swap squats because my knee feels uncomfortable")
    if st.button("Revise program", type="primary", width="stretch"):
        if not revision.strip():
            st.warning("Please describe the change first.")
        elif run_generation(st.session_state["profile"], revision.strip(), st.session_state["result"]["program"]):
            st.rerun()


def render_exercises(day, d_idx, rid):
    """Interactive checklist: tick an exercise and the progress cards update."""
    done = st.session_state["done"]
    for i, ex in enumerate(day["exercises"]):
        checked = (rid, d_idx, i) in done
        wk = f"cb_{rid}_{d_idx}_{i}"
        if wk not in st.session_state:
            st.session_state[wk] = checked
        with st.container(key=f"exrow_{d_idx}_{i}"):
            c1, c2 = st.columns([0.06, 1], vertical_alignment="center", gap="small")
            c1.checkbox("Mark as done", key=wk, on_change=toggle_done, args=(rid, d_idx, i), label_visibility="collapsed")
            note = f'<div class="ex-note">{esc(ex["notes"])}</div>' if ex.get("notes") else ""
            c2.markdown(
                " ".join(
                    f'<div class="ex{" done" if checked else ""}"><div><div class="ex-name">{esc(ex["name"])}</div>{note}</div>'
                    f'<span class="ex-chip">{esc(str(ex.get("muscle", "")).title())}</span>'
                    f'<div class="ex-sets"><b>{ex["sets"]}</b> × {esc(ex["reps"])}</div>'
                    f'<div class="ex-rest">{ex["rest_seconds"]} s rest</div></div>'.split()
                ),
                unsafe_allow_html=True,
            )


# ---------- dashboard ----------
def render_dashboard(program, result, profile):
    rid = current_rid()
    sets, exercises, rest = per_day_stats(program)
    n_days = len(program["days"])
    slots = SCHEDULES.get(n_days) or list(range(min(n_days, 7)))
    day_labels = [d["day"] for d in program["days"]]
    dones, totals = day_progress(program, rid)
    all_done, all_total = sum(dones), sum(totals)
    sessions_done = sum(1 for a, b in zip(dones, totals) if b and a == b)
    pct_done = round(all_done / all_total * 100) if all_total else 0

    if not result["valid"]:
        st.warning("This program did not pass all safety rules: " + "; ".join(result["errors"]))

    # --- row 1: training load + calendar (one grid so both cards have equal height) ---
    html(
        '<div class="grid-top">'
        f'<div class="card"><div class="card-head"><h4>Training load</h4><span class="muted">Per day · hover the charts</span></div>'
        f'<div class="stats">{stat_card("Weekly sets", sets, LIME, day_labels, " sets")}'
        f'{stat_card("Exercises", exercises, ORANGE, day_labels, " exercises")}'
        f'{stat_card("Avg rest", rest, "#7F8CFF", day_labels, " s")}</div></div>'
        f'{calendar_card(slots, program)}</div>'
    )

    # --- row 2: small cards (left) + my sessions (right) ---
    mid_l, mid_r = st.columns([1, 2.3], gap="medium")
    with mid_l:
        if result["valid"]:
            safety_ring, status, sub_text = ring(1.0, LIME, "OK"), "Passed", "All safety rules met"
        else:
            safety_ring, status, sub_text = ring(0.55, ORANGE, "!"), "Review", "Some rules were not met"
        cap = LEVEL_WEEKLY_MUSCLE_CAP.get(profile.get("level", ""), 22)
        bars = ""
        for muscle, total in list(muscle_volume(program).items())[:7]:
            width = min(total / cap, 1) * 100
            color = LIME if total <= cap else ORANGE
            tip = f"{muscle}: {total} of {cap} recommended weekly sets"
            bars += (
                f'<div class="bar-row" title="{esc(tip)}"><div class="top"><span>{esc(muscle)}</span>'
                f'<span class="muted">{total} / {cap} sets</span></div>'
                f'<div class="bar"><span style="width:{width:.0f}%;background:{color}"></span></div></div>'
            )
        html(
            '<div class="stack">'
            f'<div class="card"><h4>Safety check</h4><div class="ring-wrap"><div>'
            f'<div style="font-size:1.3rem;font-weight:700">{status}</div>'
            f'<div class="muted">{sub_text}</div>'
            f'<div class="muted" style="margin-top:6px">{result["attempts"]} attempt(s) · {result["seconds"]} s</div>'
            f'</div>{safety_ring}</div></div>'
            f'<div class="card"><h4>Weekly progress</h4><div class="ring-wrap"><div>'
            f'<div style="font-size:1.3rem;font-weight:700">{all_done} / {all_total}</div>'
            f'<div class="muted">exercises completed</div>'
            f'<div class="muted" style="margin-top:6px">{sessions_done} of {n_days} sessions done</div>'
            f'</div>{ring(pct_done / 100, LIME, f"{pct_done}%")}</div></div>'
            f'<div class="card"><h4>Weekly volume</h4>{bars}</div>'
            '</div>'
        )

    with mid_r:
        with st.container(border=True, key="sessions_card"):
            sel = min(st.session_state.get("sel_day", 0), n_days - 1)
            h1, h2, h3 = st.columns([2.2, 1.35, 1], gap="small", vertical_alignment="center")
            h1.markdown("#### My sessions")
            with st.container(key="session_actions"):
                h2.button("Complete session", key="complete_btn", icon=":material/done_all:", width="stretch",
                          on_click=complete_day, args=(rid, sel, totals[sel]))
                h3.button("Reset", key="reset_btn", icon=":material/restart_alt:", width="stretch",
                          on_click=reset_progress, args=(rid,))

            with st.container(key="tiles"):
                items = list(range(n_days)) + ["add"]
                for start in range(0, len(items), TILES_PER_ROW):
                    cols = st.columns(TILES_PER_ROW, gap="small")
                    for col, item in zip(cols, items[start:start + TILES_PER_ROW]):
                        with col:
                            if item == "add":
                                if st.button(":material/add:  \nRevise program", key="tile_add", width="stretch"):
                                    revision_dialog()
                            else:
                                d = program["days"][item]
                                d_sets = sum(ex["sets"] for ex in d["exercises"])
                                weekday = WEEKDAYS[slots[item]] if item < len(slots) else ""
                                mark = ""
                                st.button(
                                    f"**{d['focus']}**  \n{weekday} · {d_sets} sets  \n{dones[item]}/{totals[item]} done{mark}",
                                    key=f"tile_{item}",
                                    type="primary" if item == sel else "secondary",
                                    on_click=select_day,
                                    args=(item,),
                                    width="stretch",
                                )

            day = program["days"][sel]
            day_sets = sum(ex["sets"] for ex in day["exercises"])
            day_pct = round(dones[sel] / totals[sel] * 100) if totals[sel] else 0
            html(
                f'<div class="day-tile"><div class="row"><div><div class="t">{esc(day["day"])} · {esc(day["focus"])}</div>'
                f'<div class="s">{len(day["exercises"])} exercises · {day_sets} sets · {dones[sel]} done</div></div>'
                f'<div class="pct">{day_pct}%</div></div>'
                f'<div class="bar"><span style="width:{day_pct}%"></span></div></div>'
            )
            render_exercises(day, sel, rid)

    # --- row 3: coach note ---
    chips = "".join(f'<span class="chip">{esc(g)}</span>' for g in program.get("guidelines_used", []))
    html(
        f'<div class="card" style="margin-top:1rem"><h4>Coach note</h4>'
        f'<div style="margin-bottom:12px">{esc(program["safety_note"])}</div>'
        f'<div class="muted" style="margin-bottom:6px">Guidelines used · model {esc(result["model"])}</div>{chips}'
        f'<div class="muted" style="margin-top:10px">AI-generated programs are not a substitute for a qualified coach.</div></div>'
    )


st.session_state.setdefault("active_id", None)
st.session_state.setdefault("sel_day", 0)
st.session_state.setdefault("done", set())

result = st.session_state.get("result")
has_program = bool(result and result["program"])

# ---------- Sidebar: logo on top, pill of round buttons below ----------
with st.sidebar:
    html(logo_html())
    with st.container(key="rail_pill"):
        st.button("", icon=":material/home:", key="rail_home", help="Home / new program", on_click=go_home,
                  type="primary" if st.session_state.get("active_id") is None else "secondary")
        for item in list_programs()[:MAX_HISTORY_IN_RAIL]:
            p = json.loads(item["profile_json"])
            tip = f"#{item['id']}  {p.get('level', '')} · {p.get('goal', '')} · {p.get('days', '')} days"
            st.button(
                "",
                icon=GOAL_ICONS.get(p.get("goal"), DEFAULT_HISTORY_ICON),
                key=f"hist_{item['id']}",
                help=tip,
                type="primary" if st.session_state.get("active_id") == item["id"] else "secondary",
                on_click=load_history,
                args=(item["id"],),
            )

# ---------- Sticky head bar: app name on the left, New program on the right ----------
with st.container(key="headbar"):
    hb1, hb2, hb3 = st.columns([4, 0.9, 1.1], vertical_alignment="center", gap="medium")
    with hb1:
        html('<div class="brand"><div class="brand-name">Voltra</div>'
             '<div class="brand-sub">AI generated gym programs</div></div>')
    with hb2:
        active = st.session_state.get("active_id")
        if has_program and active is not None:
            if st.button("Delete", key="delete_btn", icon=":material/delete:", width="stretch"):
                confirm_delete_dialog(active, program_label(active, st.session_state.get("profile", {})))
    with hb3:
        if has_program:
            st.button("New program", key="new_btn", icon=":material/add:", on_click=go_home, width="stretch")

# ---------- Page heading: greeting on Home, program title on the training page ----------
if has_program:
    prof = st.session_state.get("profile", {})
    tags = [prof.get("level"), prof.get("goal"), prof.get("equipment"), f"{prof.get('days')} days"]
    tag_html = "".join(f'<span class="tag">{esc(t)}</span>' for t in tags if t)
    if prof.get("limits"):
        tag_html += f'<span class="tag warn">Limitation: {esc(prof["limits"])}</span>'
    program = result["program"]
    html(
        f'<div class="hero"><div class="eyebrow">Your training program</div>'
        f'<h1>{esc(program["split_name"])} Program</h1><div class="chips">{tag_html}</div>'
        f'<div class="sub">{esc(program["summary"])}</div></div>'
    )
else:
    html('<div class="hello"><h1>Hello there!</h1><p>Ready for today\'s session?</p></div>')

# ---------- Home: the profile form (only here) ----------
submitted = False
if not has_program:
    with st.container(border=True, key="profile_bar"):
        html(
            '<div class="pb-head"><h4>Create your program</h4>'
            '<p>Tell the AI about your training and it will build your weekly plan.</p></div>'
        )
        with st.form("profile_form", border=False):
            r1 = st.columns([1, 1, 1, 1.25], gap="large")
            level = r1[0].selectbox("Level", LEVELS)
            goal = r1[1].selectbox("Goal", GOALS)
            equipment = r1[2].selectbox("Equipment", EQUIPMENT)
            days = r1[3].slider("Training days / week", 2, 6, 3)
            r2 = st.columns([3.25, 1], gap="large", vertical_alignment="bottom")
            limits = r2[0].text_input("Injuries / limitations", placeholder="Optional, e.g. knee pain during deep squats")
            submitted = r2[1].form_submit_button("Generate program", type="primary", width="stretch")
        st.caption("AI-generated programs are not a substitute for a qualified coach.")

# ---------- Home: how it works ----------
if not has_program:
    html(
        '<div class="card" style="margin-top:0"><h4>How it works</h4>'
        '<div class="muted" style="font-size:0.95rem;line-height:1.8">'
        '1. Fill in your level, goal, training days and equipment, then press <b>Generate program</b>.<br>'
        '2. The AI builds a weekly plan from the guideline documents in <b>knowledge/</b>.<br>'
        '3. Rule-based safety checks validate the plan, and the AI retries if it fails.<br>'
        '4. Open a session, tick off exercises as you train and watch your weekly progress update.<br>'
        '5. Past programs are in the round buttons on the left.</div></div>'
    )

# ---------- Home: saved programs (open or delete any of them) ----------
if not has_program:
    saved = list_programs()
    if saved:
        html('<div style="margin: 2rem 0 0.9rem 0; font-size: 1.15rem; font-weight: 700;">Saved programs</div>')
        for item in saved:
            prof = json.loads(item["profile_json"])
            when = dt.datetime.fromisoformat(item["created_at"]).strftime("%d %b %Y, %H:%M")
            emoji = ""
            limit = f" · {esc(prof['limits'])}" if prof.get("limits") else ""
            with st.container(key=f"exrow_saved_{item['id']}"):
                c1, c2, c3 = st.columns([5, 1, 0.55], vertical_alignment="center", gap="small")
                c1.markdown(
                    f'<div><div class="saved-t">{emoji} {esc(prof.get("level", ""))} · {esc(prof.get("goal", ""))} · '
                    f'{esc(prof.get("days", ""))} days</div>'
                    f'<div class="saved-s">{esc(prof.get("equipment", ""))}{limit} · {when}</div></div>',
                    unsafe_allow_html=True,
                )
                c2.button("Open", key=f"open_{item['id']}", on_click=load_history, args=(item["id"],), width="stretch")
                if c3.button("", icon=":material/delete:", key=f"del_{item['id']}", help="Delete this program"):
                    confirm_delete_dialog(item["id"], program_label(item["id"], prof))

if submitted:
    if run_generation({"level": level, "goal": goal, "days": days, "equipment": equipment, "limits": limits.strip()}):
        st.rerun()  # refresh the rail so the new program appears and is highlighted

# ---------- Main content ----------
if has_program:
    render_dashboard(result["program"], result, st.session_state.get("profile", {}))