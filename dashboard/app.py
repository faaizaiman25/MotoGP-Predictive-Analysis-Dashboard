import os
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import unicodedata
import re
import base64
import html
import requests
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

# =========================================================
# PROJECT CONFIGURATION
# =========================================================
def _find_project_root():
    """Project folder = the folder that holds data/ (and etl/). Normally app.py is in
    <project>/dashboard/app.py, but this also works if app.py sits in the project
    root itself (e.g. D:\\motogp_bigdata_fyp_new\\app.py)."""
    here = Path(__file__).resolve().parent
    for candidate in [here.parent, here, here.parent.parent]:
        if (candidate / "data").is_dir() or (candidate / "etl").is_dir():
            return candidate
    return here.parent


PROJECT_ROOT = _find_project_root()
# Images / CSS: <project>/dashboard/assets, or an assets folder next to app.py.
ASSETS_DIR = next((p for p in [PROJECT_ROOT / "dashboard" / "assets", Path(__file__).resolve().parent / "assets"]
                   if p.is_dir()), PROJECT_ROOT / "dashboard" / "assets")
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Data-source mode
#   CSV mode  (IS_CLOUD=True) : committed CSV files in the repo (Streamlit Cloud).
#   Hive mode (IS_CLOUD=False): local Apache Hive through etl/hive_connector.py.
# Order: STREAMLIT_CLOUD in Secrets/env wins. Without it, auto-detect:
# Streamlit Community Cloud runs apps from /mount/src -> CSV; on your own PC
# (e.g. D:\motogp_bigdata_fyp_new) the Hive connector is used if it imports.
# If Hive is unreachable at runtime, every loader falls back to the CSV files.
try:
    HiveConnector = None
    from etl.hive_connector import HiveConnector
except Exception as _hive_import_error:
    HIVE_IMPORT_ERROR = _hive_import_error
else:
    HIVE_IMPORT_ERROR = None

_cloud_setting = os.getenv("STREAMLIT_CLOUD")
try:
    if "STREAMLIT_CLOUD" in st.secrets:
        _cloud_setting = st.secrets["STREAMLIT_CLOUD"]
except Exception:
    pass  # no secrets.toml on this machine

if _cloud_setting is not None:
    IS_CLOUD = str(_cloud_setting).strip().lower() in {"true", "1", "yes", "on"}
else:
    IS_CLOUD = str(PROJECT_ROOT).replace("\\", "/").startswith("/mount/src") or HiveConnector is None
if HiveConnector is None:
    IS_CLOUD = True  # cannot use Hive without the connector

st.set_page_config(
    page_title="MotoGP Predictive Analytics",
    page_icon="🏁",
    layout="wide",
    initial_sidebar_state="expanded"
)

CSS_PATH = ASSETS_DIR / "style.css"
if CSS_PATH.exists():
    with open(CSS_PATH, "r", encoding="utf-8-sig") as css_file:
        st.markdown(f"<style>{css_file.read()}</style>", unsafe_allow_html=True)


import plotly.io as pio
import difflib

_tpl = go.layout.Template(pio.templates["plotly_dark"])
_tpl.layout.colorway = ["#e32645", "#ff9b4a", "#f5f5f7", "#4cc3ff", "#7bd88f", "#b48cff", "#ffd23f", "#9aa0ad"]
_tpl.layout.paper_bgcolor = "rgba(0,0,0,0)"
_tpl.layout.plot_bgcolor = "rgba(22,24,32,.55)"
_tpl.layout.font = dict(family="Barlow, Segoe UI, sans-serif", color="#e9e9ef")
_tpl.layout.title.font = dict(family="Barlow Condensed, Arial Narrow, sans-serif", size=22, color="#ffffff")
_tpl.layout.xaxis = dict(gridcolor="rgba(255,255,255,.07)", zerolinecolor="rgba(255,255,255,.12)")
_tpl.layout.yaxis = dict(gridcolor="rgba(255,255,255,.07)", zerolinecolor="rgba(255,255,255,.12)")
_tpl.layout.hoverlabel = dict(bgcolor="#1b1d27", bordercolor="#e32645", font=dict(family="Barlow, sans-serif", color="#fff"))
_tpl.layout.coloraxis = dict(colorscale=[[0, "#2a1822"], [.5, "#e32645"], [1, "#ffd23f"]])
pio.templates["motogp"] = _tpl
pio.templates.default = "motogp"

SIDEBAR_CSS = """
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #101116 0%, #171820 55%, #101116 100%);
    border-right: 1px solid rgba(255,255,255,.08);
}
[data-testid="stSidebar"] > div:first-child { padding-top: 1.15rem; }
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
    color: #e9e9ef;
}
[data-testid="stSidebar"] .motogp-brand {
    padding: 16px 14px 18px;
    margin: 0 0 18px 0;
    border: 1px solid rgba(255,255,255,.10);
    border-left: 4px solid #e32645;
    border-radius: 14px;
    background: linear-gradient(135deg, rgba(227,38,69,.18), rgba(255,255,255,.035));
}
[data-testid="stSidebar"] .motogp-brand-title {
    font-size: 1.16rem;
    line-height: 1.25;
    font-weight: 800;
    color: #fff;
    letter-spacing: .2px;
}
[data-testid="stSidebar"] .motogp-brand-sub {
    margin-top: 7px;
    font-size: .70rem;
    color: #c0c2cc;
    letter-spacing: 1.1px;
    font-weight: 700;
}
[data-testid="stSidebar"] .motogp-brand-line {
    height: 3px;
    width: 58px;
    margin-top: 13px;
    border-radius: 8px;
    background: linear-gradient(90deg, #e32645, #ff9b4a);
}
[data-testid="stSidebar"] .nav-section {
    margin: 17px 0 7px;
    padding: 9px 11px;
    border: 1px solid rgba(255,255,255,.07);
    border-left: 3px solid #e32645;
    border-radius: 9px;
    background: linear-gradient(100deg, rgba(227,38,69,.13), rgba(255,255,255,.025));
    color: #f4f4f7;
    font-size: .72rem;
    font-weight: 850;
    letter-spacing: .8px;
    text-transform: uppercase;
}
[data-testid="stSidebar"] div.stButton > button {
    min-height: 40px;
    margin: 2px 0;
    padding: 7px 11px;
    border-radius: 9px;
    border: 1px solid rgba(255,255,255,.10);
    background: rgba(255,255,255,.045);
    color: #e8e8ee;
    text-align: left;
    transition: all .18s ease-in-out;
}
[data-testid="stSidebar"] div.stButton > button:hover {
    border-color: rgba(227,38,69,.85);
    background: rgba(227,38,69,.13);
    color: #fff;
    transform: translateX(2px);
}
[data-testid="stSidebar"] div.stButton > button[kind="primary"] {
    background: linear-gradient(100deg, #c91f3c, #ed3655);
    border: 1px solid #f04b66;
    color: #fff;
    box-shadow: 0 5px 16px rgba(227,38,69,.22);
    font-weight: 700;
}
[data-testid="stSidebar"] .sidebar-status {
    margin-top: 18px;
    padding: 12px;
    border-radius: 12px;
    border: 1px solid rgba(255,255,255,.09);
    background: rgba(255,255,255,.035);
    color: #bfc1cb;
    font-size: .76rem;
    line-height: 1.65;
}
[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"] {
    color: #fff;
}
@media (max-width: 800px) {
    [data-testid="stSidebar"] .motogp-brand-title { font-size: 1.02rem; }
}
"""

# =========================================================
# STREAMLIT COMPATIBILITY  (use_container_width is removed in new releases)
# =========================================================
_ST_VER = tuple(int(x) for x in re.findall(r"\d+", st.__version__)[:2])
STRETCH = {"width": "stretch"} if _ST_VER >= (1, 50) else {"use_container_width": True}

# =========================================================
# DESIGN SYSTEM  (single theme block: fonts, layout, components)
# =========================================================
THEME_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Barlow+Condensed:ital,wght@0,600;0,700;0,800;1,800&family=Barlow:wght@400;500;600;700&display=swap');
:root{--mg-red:#e32645;--mg-red2:#ff4d6a;--mg-amber:#ff9b4a;--mg-bg:#0b0c11;--mg-card:#151720;
      --mg-line:rgba(255,255,255,.09);--mg-muted:#9aa1b2;}
html, body, [class*="css"], .stApp { font-family:'Barlow','Segoe UI',sans-serif; }
.stApp { background:
   radial-gradient(1100px 480px at 88% -8%, rgba(227,38,69,.18), transparent 60%),
   radial-gradient(800px 420px at -6% 0%, rgba(255,155,74,.07), transparent 60%), var(--mg-bg); }
#MainMenu, footer { visibility:hidden; }
[data-testid="stHeader"] { background:transparent; }
.block-container { padding-top:1.4rem; padding-bottom:3rem; max-width:1480px; }
h1,h2,h3 { font-family:'Barlow Condensed','Arial Narrow',sans-serif !important; font-style:italic;
           font-weight:800 !important; letter-spacing:.6px; text-transform:uppercase; }
h2 { border-left:5px solid var(--mg-red); padding-left:12px; font-size:1.75rem !important; }
h3 { font-size:1.28rem !important; color:#f3f4f8; }
hr { border-color:var(--mg-line) !important; }

/* hero */
.mg-hero{position:relative;overflow:hidden;display:flex;align-items:center;gap:22px;padding:26px 30px 30px;
  margin:0 0 22px;border-radius:20px;border:1px solid rgba(255,255,255,.10);border-left:5px solid var(--mg-red);
  background:linear-gradient(115deg,#171923 0%,#241821 55%,#14151c 100%);box-shadow:0 18px 40px rgba(0,0,0,.35);}
.mg-hero:before{content:"";position:absolute;right:-70px;top:-90px;width:320px;height:320px;border-radius:50%;
  background:radial-gradient(circle,rgba(227,38,69,.32),transparent 70%);pointer-events:none;}
.mg-hero:after{content:"";position:absolute;left:0;right:0;bottom:0;height:7px;opacity:.85;
  background:repeating-linear-gradient(90deg,#fff 0 12px,#111 12px 24px);}
.mg-hero-logo{height:70px;width:auto;position:relative;z-index:1;filter:drop-shadow(0 4px 10px rgba(0,0,0,.5));}
.mg-hero-body{position:relative;z-index:1;min-width:0;}
.mg-kicker{font-size:.72rem;letter-spacing:2.4px;font-weight:800;color:#ff6b83;text-transform:uppercase;}
.mg-title{font-family:'Barlow Condensed','Arial Narrow',sans-serif;font-style:italic;font-weight:800;
  text-transform:uppercase;font-size:clamp(1.9rem,3.6vw,3rem);line-height:1.04;color:#fff;margin:5px 0 0;letter-spacing:.5px;}
.mg-sub{color:#b4bac8;font-size:.95rem;margin-top:9px;max-width:820px;line-height:1.5;}
.mg-chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px;}
.mg-chip{padding:4px 12px;border-radius:99px;font-size:.74rem;font-weight:700;letter-spacing:.5px;
  background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.12);color:#e6e8ee;}
.mg-chip.red{background:rgba(227,38,69,.18);border-color:rgba(255,100,125,.5);color:#ffdce2;}

/* tabs */
[data-baseweb="tab-list"]{gap:4px;border-bottom:1px solid var(--mg-line);}
button[data-baseweb="tab"]{background:transparent;border-radius:10px 10px 0 0;padding:10px 18px;
  font-family:'Barlow Condensed',sans-serif;font-weight:700;letter-spacing:.9px;text-transform:uppercase;
  font-size:1.02rem;color:#aab0bf;transition:all .15s;}
button[data-baseweb="tab"]:hover{color:#fff;background:rgba(255,255,255,.04);}
button[data-baseweb="tab"][aria-selected="true"]{color:#fff;background:linear-gradient(180deg,rgba(227,38,69,.20),transparent);}
[data-baseweb="tab-highlight"]{background:var(--mg-red) !important;height:3px !important;}

/* cards, metrics, charts, tables, inputs */
[data-testid="stMetric"]{background:linear-gradient(145deg,#1d1f29,#13141b);border:1px solid var(--mg-line);
  border-top:3px solid var(--mg-red);border-radius:14px;padding:13px 16px;transition:transform .15s,border-color .15s;}
[data-testid="stMetric"]:hover{transform:translateY(-2px);border-color:rgba(255,100,125,.55);}
[data-testid="stMetricLabel"] p{color:var(--mg-muted);text-transform:uppercase;letter-spacing:1px;font-size:.72rem;font-weight:700;}
[data-testid="stMetricValue"]{font-family:'Barlow Condensed',sans-serif;font-weight:800;font-size:2.05rem;}
[data-testid="stPlotlyChart"]{border:1px solid var(--mg-line);border-radius:16px;padding:8px;
  background:linear-gradient(145deg,rgba(29,31,40,.55),rgba(17,18,24,.55));}
[data-testid="stDataFrame"]{border:1px solid var(--mg-line);border-radius:12px;overflow:hidden;}
[data-testid="stImage"] img{border-radius:12px;}
div[data-testid="stVerticalBlockBorderWrapper"]{border-radius:16px;}
[data-testid="stExpander"]{border:1px solid var(--mg-line);border-radius:14px;background:rgba(255,255,255,.02);}
[data-baseweb="select"] > div, [data-baseweb="input"] > div{background:#141620 !important;
  border-color:rgba(255,255,255,.12) !important;border-radius:10px !important;}
[data-baseweb="select"] > div:focus-within, [data-baseweb="input"] > div:focus-within{border-color:var(--mg-red) !important;}
.stApp label p{color:#c9cdd8;font-weight:600;}
div.stButton > button[kind="primary"], .stDownloadButton > button{border-radius:10px;font-weight:700;letter-spacing:.4px;}
.main div.stButton > button[kind="primary"]{background:linear-gradient(100deg,#c91f3c,#ed3655);border:1px solid #f04b66;
  box-shadow:0 6px 18px rgba(227,38,69,.25);}
::-webkit-scrollbar{width:9px;height:9px}::-webkit-scrollbar-thumb{background:#2c2f3b;border-radius:9px}

/* prediction result + step cards */
.mg-result{padding:22px 26px;border-radius:18px;border:1px solid var(--mg-line);margin:6px 0 16px;
  background:linear-gradient(120deg,#1a1c26,#13141b);}
.mg-result.yes{border-left:6px solid #2ecc8f;background:linear-gradient(120deg,rgba(46,204,143,.14),#13141b 60%);}
.mg-result.no{border-left:6px solid var(--mg-red);background:linear-gradient(120deg,rgba(227,38,69,.16),#13141b 60%);}
.mg-result-main{font-family:'Barlow Condensed',sans-serif;font-style:italic;font-weight:800;font-size:2.4rem;
  text-transform:uppercase;color:#fff;line-height:1.1;margin-top:4px;}
.mg-steps{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:8px 0 18px;}
.mg-step{padding:15px 17px;border-radius:14px;border:1px solid var(--mg-line);border-top:3px solid var(--mg-red);
  background:linear-gradient(145deg,#1d1f29,#13141b);}
.mg-step b{display:block;color:#fff;font-family:'Barlow Condensed',sans-serif;font-size:1.1rem;letter-spacing:.6px;
  text-transform:uppercase;margin-bottom:5px;}
.mg-step span{color:#aeb4c2;font-size:.86rem;line-height:1.45;}
.mg-strip{height:105px;box-sizing:border-box;padding:13px 18px;border-radius:14px;border:1px solid rgba(227,38,69,.45);
  background:linear-gradient(110deg,#191b25,#251820);overflow:hidden;}
.mg-strip-k{font-size:11px;letter-spacing:1.5px;color:#ff8798;font-weight:800;}
.mg-strip-v{font-size:1.15rem;font-weight:900;color:#fff;margin-top:4px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
.mg-strip-s{font-size:.8rem;color:#c7c9d3;margin-top:3px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
.team-kpi-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;width:100%;margin-top:10px;}
.team-kpi-card{min-width:0;padding:11px 9px;border:1px solid rgba(255,255,255,.12);border-top:3px solid #e32645;border-radius:12px;
  background:linear-gradient(145deg,#1d1e26,#15161c);box-sizing:border-box;overflow:hidden;}
.team-kpi-label{color:#aeb5c5;font-size:12px;margin-bottom:6px;white-space:nowrap;text-transform:uppercase;letter-spacing:.8px;}
.team-kpi-value{color:#fff;font-size:clamp(16px,1.8vw,24px);font-weight:850;white-space:nowrap;font-variant-numeric:tabular-nums;}
/* section titles (global) */
.lt-section-kicker{color:#ff526d;font-size:.70rem;font-weight:900;letter-spacing:2.4px;text-transform:uppercase;margin:22px 0 6px}
.lt-section-title{font-family:'Barlow Condensed',sans-serif;font-style:italic;text-transform:uppercase;font-size:1.65rem;font-weight:800;
  letter-spacing:.4px;color:#f7f7fa;margin:0 0 4px;border-left:5px solid var(--mg-red);padding-left:12px}
.lt-section-copy{color:#aeb4c2;font-size:.86rem;margin:0 0 14px}
/* latest results 2026 */
.lr-hero{position:relative;overflow:hidden;padding:26px 30px;border-radius:20px;margin:4px 0 16px;
  background:linear-gradient(120deg,#2a0f18 0%,#1a1c26 45%,#151720 100%);border:1px solid rgba(227,38,69,.5);
  box-shadow:0 18px 40px rgba(0,0,0,.35)}
.lr-hero:after{content:"";position:absolute;right:-60px;top:-80px;width:300px;height:300px;border-radius:50%;
  background:radial-gradient(circle,rgba(255,210,63,.18),transparent 70%)}
.lr-kicker{color:#ffd23f;font-size:.74rem;font-weight:900;letter-spacing:2.4px}
.lr-title{font-family:'Barlow Condensed',sans-serif;font-style:italic;font-weight:800;text-transform:uppercase;
  font-size:clamp(1.9rem,3.4vw,2.9rem);color:#fff;line-height:1.05;margin-top:6px}
.lr-sub{color:#c7c9d3;margin-top:8px;font-size:.95rem}
.lr-podium{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;align-items:end;padding:10px 4px 0}
.lr-step{display:flex;flex-direction:column;align-items:center;text-align:center}
.lr-photo{width:100%;max-width:190px;height:180px;object-fit:contain;object-position:bottom;
  background:radial-gradient(circle at 50% 40%,rgba(227,38,69,.25),transparent 70%)}
.lr-initials{display:flex;align-items:center;justify-content:center;font:800 3rem 'Barlow Condensed',sans-serif;color:#e32645;font-style:italic}
.lr-name{color:#fff;font-weight:900;font-size:1.02rem;margin-top:6px;line-height:1.2}
.lr-num{color:#ff8798;font-weight:800;font-size:.8rem}
.lr-team{color:#aeb4c2;font-size:.78rem;margin:3px 0 8px;min-height:1.2em}
.lr-block{width:100%;border-radius:12px 12px 0 0;display:flex;align-items:flex-start;justify-content:center;padding-top:12px;
  background:linear-gradient(180deg,#2b2e3b,#14161d);box-shadow:inset 0 1px 0 rgba(255,255,255,.08)}
.lr-block span{font-family:'Barlow Condensed',sans-serif;font-style:italic;font-weight:800;font-size:2.6rem;color:rgba(255,255,255,.85)}
.lr-block.p1{background:linear-gradient(180deg,#5a4512,#1d1a12)} .lr-block.p1 span{color:#ffd23f}
.lr-card{padding:18px 20px;border-radius:16px;border:1px solid var(--mg-line);background:linear-gradient(145deg,#1d1f29,#13141b);
  color:#e6e8ee;line-height:2;font-size:1rem}
.lr-card-k{color:#ff8798;font-size:.72rem;font-weight:900;letter-spacing:1.8px}
.lr-muted{color:#9aa1b2;font-size:.85rem}
.lr-tiles{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:18px 0 6px}
.lr-tile{padding:16px 18px;border-radius:16px;border:1px solid var(--mg-line);border-top:3px solid var(--mg-red);
  background:linear-gradient(145deg,#1d1f29,#13141b);transition:transform .15s}
.lr-tile:hover{transform:translateY(-3px)}
.lr-tile-i{font-size:1.5rem}.lr-tile-k{color:#9aa1b2;font-size:.72rem;font-weight:800;letter-spacing:1px;text-transform:uppercase;margin-top:4px}
.lr-tile-v{color:#fff;font-family:'Barlow Condensed',sans-serif;font-weight:800;font-size:1.7rem;line-height:1.15;
  white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.lr-tile-s{color:#c7c9d3;font-size:.8rem}
.lr-wins{display:flex;gap:12px;overflow-x:auto;padding:4px 2px 12px;scroll-snap-type:x mandatory}
.lr-win{flex:0 0 165px;scroll-snap-align:start;padding:12px;border-radius:14px;border:1px solid var(--mg-line);border-top:4px solid #e32645;
  background:linear-gradient(160deg,#20232d,#12131a);text-align:center}
.lr-win img{width:100%;height:120px;object-fit:contain;object-position:bottom}
.lr-mini-init{height:120px;display:flex;align-items:center;justify-content:center;font:800 2.4rem 'Barlow Condensed',sans-serif;
  color:#e32645;font-style:italic}
.lr-win-r{color:#ffd23f;font-weight:900;font-size:.75rem;letter-spacing:1.5px;text-align:left}
.lr-win-e{color:#9aa1b2;font-size:.72rem;margin-top:6px;min-height:2.2em;line-height:1.1}
.lr-win-n{color:#fff;font-weight:900;font-size:.92rem;margin-top:3px}
.lr-win-t{color:#aeb4c2;font-size:.72rem}
@media(max-width:900px){.lr-tiles{grid-template-columns:repeat(2,1fr)}.lr-photo{height:120px}}
h3{border-left:4px solid var(--mg-red);padding-left:10px;}
[data-testid="stExpander"] summary{font-weight:700;}
/* chart guides, friendly alerts, page intros */
.mg-guide,.mg-intro{margin:-4px 0 20px;padding:12px 16px;border-radius:12px;border:1px solid var(--mg-line);
  background:rgba(255,255,255,.025);color:#c9cdd8;font-size:.88rem;line-height:1.55;display:grid;gap:6px;}
.mg-intro{margin:0 0 18px;border-left:4px solid var(--mg-red);background:linear-gradient(100deg,rgba(227,38,69,.08),rgba(255,255,255,.02));}
.mg-guide-tag{display:inline-block;margin-right:8px;padding:1px 8px;border-radius:99px;font-size:.70rem;font-weight:800;
  letter-spacing:.5px;text-transform:uppercase;background:rgba(76,195,255,.14);color:#9fdcff;}
.mg-guide-tag.why{background:rgba(255,155,74,.15);color:#ffc89b;}
.mg-guide-tag.insight{background:rgba(46,204,143,.15);color:#8ff0c6;}
.mg-alert{padding:16px 18px;border-radius:14px;margin:6px 0 12px;border:1px solid var(--mg-line);border-left:5px solid #ffb347;
  background:linear-gradient(110deg,rgba(255,179,71,.10),rgba(255,255,255,.02));}
.mg-alert.error{border-left-color:var(--mg-red);background:linear-gradient(110deg,rgba(227,38,69,.12),rgba(255,255,255,.02));}
.mg-alert.info{border-left-color:#4cc3ff;background:linear-gradient(110deg,rgba(76,195,255,.10),rgba(255,255,255,.02));}
.mg-alert-title{font-weight:800;color:#fff;font-size:1rem;margin-bottom:4px;}
.mg-alert-text{color:#c9cdd8;font-size:.9rem;line-height:1.5;margin-top:3px;}
@media(max-width:800px){.mg-steps{grid-template-columns:1fr}.mg-hero{padding:20px 18px 24px}.mg-hero-logo{height:48px}}
"""
st.markdown(f"<style>{THEME_CSS}\n{SIDEBAR_CSS}</style>", unsafe_allow_html=True)


def page_header(title, subtitle="", kicker="MotoGP Analytics Hub", chips=None, logo=None):
    """Consistent hero banner used at the top of every page."""
    chip_html = "".join(
        f'<span class="mg-chip{" red" if i == 0 else ""}">{html.escape(str(c))}</span>'
        for i, c in enumerate(chips or []))
    logo_html = ""
    if logo and Path(logo).exists():
        mime = "image/png" if Path(logo).suffix.lower() == ".png" else "image/jpeg"
        logo_html = (f'<img class="mg-hero-logo" alt="logo" '
                     f'src="data:{mime};base64,{base64.b64encode(Path(logo).read_bytes()).decode("ascii")}">')
    st.markdown(
        f'<div class="mg-hero">{logo_html}<div class="mg-hero-body">'
        f'<div class="mg-kicker">{html.escape(kicker)}</div>'
        f'<div class="mg-title">{html.escape(title)}</div>'
        + (f'<div class="mg-sub">{html.escape(subtitle)}</div>' if subtitle else "")
        + (f'<div class="mg-chips">{chip_html}</div>' if chip_html else "")
        + '</div></div>', unsafe_allow_html=True)

MODEL_PATH = PROJECT_ROOT / "machine_learning" / "models" / "best_model.joblib"
EXCLUDED_SESSION_IDS = [
    "ee5f8b4a-0910-469d-98f0-19b3769cd6d2",
    "c95eb694-faee-43ce-a5f0-7142acf8685e",
    "58452c1f-d739-49be-a3aa-046010b64ff1",
]

PAGES = {
    "A. Race & Performance": [
        "01. Home Dashboard",
        "02. Individual Rider Analysis",
        "03. Team Analysis",
        "04. Constructor Analysis",
        "05. Race Results",
        "06. Circuit Analysis",
    ],
    "B. Insights & Prediction": [
        "07. Trend Analysis",
        "08. Race Prediction",
        "09. Machine Learning",
        "10. Model Evaluation",
        "11. Latest Results (2026)",
    ],
}

# =========================================================
# DATA ACCESS
# =========================================================
@st.cache_data(ttl=300, show_spinner=False)
def load_cloud_csv(candidates):
    """Load a committed CSV file in the repository for Streamlit Cloud."""
    for candidate in candidates:
        path = PROJECT_ROOT / candidate
        if path.exists():
            return pd.read_csv(path, low_memory=False)
    raise FileNotFoundError("No suitable project CSV found. Tried: " + ", ".join(candidates))

HISTORICAL_CSVS = [
    "data/processed/motogp_transformed_2020_2026.csv",
    "data/raw/motogp_historical_2020_2026.csv",
]
LATEST_CSVS = ["data/raw/motogp_latest_results_2026.csv"]
LIVE_TIMING_CSVS = [
    "data/raw/motogp_live_timing_latest.csv",
    "data/processed/motogp_live_timing_transformed.csv",
]


def _clean_columns(df):
    df = df.copy()
    df.columns = [str(c).split(".")[-1] for c in df.columns]
    return df


def _hive_then_csv(hive_call, csv_candidates):
    """Use Hive in local mode; if Hive is down or the query fails, fall back to
    the committed CSV so the dashboard still shows output."""
    if not IS_CLOUD:
        try:
            df = hive_call(HiveConnector())
            if df is not None:
                return _clean_columns(df)
        except Exception:
            pass  # Hive server not running / query failed -> use the CSV copy
    return _clean_columns(load_cloud_csv(csv_candidates))


@st.cache_data(ttl=300, show_spinner=False)
def load_hive_view(view_name):
    return _hive_then_csv(lambda c: c.read_sql(f"SELECT * FROM motogp_dw.{view_name}"),
                          HISTORICAL_CSVS)


@st.cache_data(ttl=300, show_spinner=False)
def load_hive_results():
    return _hive_then_csv(lambda c: c.get_results(), HISTORICAL_CSVS)


@st.cache_data(ttl=300, show_spinner=False)
def load_latest_results():
    return _hive_then_csv(lambda c: c.get_latest_results(), LATEST_CSVS)


@st.cache_data(ttl=300, show_spinner=False)
def load_latest_view(view_name):
    allowed_views = {
        "vw_latest_rider_performance",
        "vw_latest_team_performance",
        "vw_latest_constructor_performance",
        "vw_latest_event_performance",
        "vw_latest_session_performance",
    }
    if view_name not in allowed_views:
        raise ValueError(f"Unsupported Latest Results view: {view_name}")
    return _hive_then_csv(lambda c: c.read_sql(f"SELECT * FROM motogp_dw.{view_name}"),
                          LATEST_CSVS)


@st.cache_data(ttl=30, show_spinner=False)
def load_live_timing():
    """Latest MotoGP Live Timing snapshot: Hive (local) -> CSV fallback -> empty."""
    if not IS_CLOUD:
        try:
            df = HiveConnector().get_live_timing()
            if df is not None and len(df):
                return _clean_columns(df), "Apache Hive (motogp_dw.motogp_live_timing_typed)"
        except Exception:
            pass
    for candidate in LIVE_TIMING_CSVS:
        path = PROJECT_ROOT / candidate
        if path.exists():
            return _clean_columns(pd.read_csv(path, low_memory=False)), f"CSV snapshot: {candidate}"
    # Any other live-timing CSV in data/ (newest first), e.g. data/raw/live_timing_2026-11-15.csv
    found = sorted((PROJECT_ROOT / "data").glob("**/*live*timing*.csv"), key=lambda p: p.stat().st_mtime,
                   reverse=True) if (PROJECT_ROOT / "data").is_dir() else []
    if found:
        return _clean_columns(pd.read_csv(found[0], low_memory=False)), f"CSV snapshot: {found[0].relative_to(PROJECT_ROOT)}"
    return pd.DataFrame(), "none"


LIVE_COLUMN_ALIASES = {
    "position": ["pos", "rank", "classified_position", "rider_position"],
    "rider_name": ["name", "rider", "rider_full_name", "full_name", "rider_first_name", "first_name"],
    "rider_surname": ["surname", "last_name", "rider_last_name"],
    "rider_number": ["number", "bike_number", "rider_no", "num"],
    "team_name": ["team", "team_full_name"],
    "number_of_laps": ["laps", "num_laps", "lap", "lap_count", "total_laps"],
    "gap_first": ["gap_to_first", "gap_leader", "gap_to_leader", "gap"],
    "gap_previous": ["gap_prev", "gap_to_previous"],
    "lap_time": ["time", "best_lap", "best_lap_time", "total_time"],
    "event_name": ["event", "event_title", "grand_prix", "gp_name"],
    "session_name": ["session", "session_type", "session_shortname"],
    "session_status": ["status_name", "session_state"],
    "fetched_at_utc": ["fetched_at", "collected_at", "snapshot_time", "timestamp", "collected_at_utc"],
}


def normalize_live_columns(df):
    """Accept the column names produced by the different live-timing scripts
    (raw collector CSV, transformed CSV, Hive typed table)."""
    df = df.copy()
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    for target, options in LIVE_COLUMN_ALIASES.items():
        if target not in df.columns:
            match = next((o for o in options if o in df.columns), None)
            if match:
                df[target] = df[match]
    return df


def live_timing_diagnostics():
    """Checks shown under Live Timing so anyone can see why it is (or is not) showing."""
    rows = [("Project folder used", str(PROJECT_ROOT), PROJECT_ROOT.is_dir()),
            ("Data mode", "CSV files" if IS_CLOUD else "Apache Hive (with CSV back-up)", True)]
    if HIVE_IMPORT_ERROR is not None:
        rows.append(("Hive connector (etl/hive_connector.py)", f"not usable: {type(HIVE_IMPORT_ERROR).__name__}: {HIVE_IMPORT_ERROR}", False))
    elif not IS_CLOUD:
        try:
            df = HiveConnector().get_live_timing()
            rows.append(("Hive table motogp_dw.motogp_live_timing_typed",
                         f"{0 if df is None else len(df)} rows", df is not None and len(df) > 0))
        except Exception as error:
            rows.append(("Hive table motogp_dw.motogp_live_timing_typed",
                         f"could not be read: {type(error).__name__}: {error}", False))
    for candidate in LIVE_TIMING_CSVS:
        path = PROJECT_ROOT / candidate
        if path.exists():
            try:
                sample = normalize_live_columns(pd.read_csv(path, nrows=50))
                needed = [c for c in ["position", "rider_name", "team_name", "event_name"] if c not in sample.columns]
                rows.append((f"CSV {candidate}", f"found, {len(sample)}+ rows"
                             + (f", missing columns: {', '.join(needed)}" if needed else ", columns OK"), not needed))
            except Exception as error:
                rows.append((f"CSV {candidate}", f"found but unreadable: {error}", False))
        else:
            rows.append((f"CSV {candidate}", "not found", False))
    return pd.DataFrame(rows, columns=["Check", "Result", "OK"])


@st.cache_resource(show_spinner=False)
def load_model():
    # joblib/sklearn are imported here so a missing or incompatible ML package
    # only disables the prediction pages instead of crashing the whole dashboard.
    import joblib
    return joblib.load(MODEL_PATH)

def normalize_rider_name(name):
    name = unicodedata.normalize("NFKD", str(name))
    name = "".join(c for c in name if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", name.lower())

RIDER_IMAGE_DIR = ASSETS_DIR / "riders"

def _name_key(name):
    """Order-independent key: 'MARQUEZ Marc' == 'Marc Marquez' == 'marc_marquez'."""
    text = unicodedata.normalize("NFKD", str(name))
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    tokens = sorted(t for t in re.split(r"[^a-z0-9]+", text) if t)
    return "".join(tokens)

RIDER_IMAGE_MAP = {}
if RIDER_IMAGE_DIR.exists():
    for _p in sorted(RIDER_IMAGE_DIR.iterdir()):
        if _p.suffix.lower() in [".png", ".jpg", ".jpeg", ".webp"]:
            RIDER_IMAGE_MAP[normalize_rider_name(_p.stem)] = _p
            RIDER_IMAGE_MAP.setdefault(_name_key(_p.stem), _p)
_RIDER_KEY_LIST = list(RIDER_IMAGE_MAP.keys())

@st.cache_data(ttl=86400, show_spinner=False)
def get_commons_logo(search_term):
    """Retrieve a likely team/MotoGP logo from Wikimedia Commons."""
    try:
        params = {
            "action": "query", "format": "json", "generator": "search",
            "gsrsearch": f'"{search_term}" logo', "gsrnamespace": 6,
            "gsrlimit": 8, "prop": "imageinfo", "iiprop": "url", "iiurlwidth": 500
        }
        response = requests.get(
            "https://commons.wikimedia.org/w/api.php", params=params,
            headers={"User-Agent": "MotoGP-FYP-Dashboard/1.0 (educational project)"},
            timeout=5
        )
        response.raise_for_status()
        pages = (response.json().get("query") or {}).get("pages") or {}
        items = []
        for item in pages.values():
            title = str(item.get("title", "")).lower()
            info = (item.get("imageinfo") or [{}])[0]
            url = info.get("thumburl") or info.get("url")
            if url and "logo" in title and not any(x in title for x in ["flag", "map"]):
                items.append((title, url))
        exact = [x for x in items if any(w in x[0] for w in search_term.lower().split() if len(w) > 3)]
        return (exact or items)[0][1] if (exact or items) else None
    except Exception:
        return None


def team_logo_search_name(team_name):
    value = str(team_name).lower()
    mapping = [
        (("ducati",), "Ducati Corse"), (("aprilia",), "Aprilia Racing"),
        (("ktm", "tech3"), "KTM Racing"), (("yamaha",), "Yamaha Motor Racing"),
        (("honda", "lcr"), "Honda Racing"), (("suzuki",), "Suzuki Ecstar"),
        (("gresini",), "Gresini Racing"), (("vr46", "mooney"), "VR46 Racing Team"),
        (("pramac",), "Prima Pramac Racing"), (("trackhouse",), "Trackhouse Racing")
    ]
    for tokens, query in mapping:
        if any(token in value for token in tokens):
            return query
    return str(team_name)

_WIKI_HEADERS = {"User-Agent": "MotoGP-FYP-Dashboard/1.3 (educational university project)"}


def _rider_name_variants(name):
    """'BAGNAIA Francesco', 'Francesco Bagnaia', 'francesco_bagnaia' -> ['Francesco Bagnaia', ...]."""
    raw = re.sub(r"[_\s]+", " ", str(name)).strip()
    parts = raw.split()
    variants = []
    if parts:
        if len(parts) >= 2 and parts[0].isupper() and not parts[-1].isupper():
            parts = parts[1:] + parts[:1]           # 'BAGNAIA Francesco' -> 'Francesco BAGNAIA'
        variants.append(" ".join(p.capitalize() if p.isupper() else p for p in parts))
        variants.append(" ".join(p.capitalize() if p.isupper() else p for p in reversed(parts)))
    return list(dict.fromkeys(v for v in variants if v))


@st.cache_data(ttl=7 * 86400, show_spinner=False)
def wiki_rider_photo(name):
    """Real photo of the rider from his Wikipedia article (only if the article is
    about a motorcycle racer, so we never show the wrong person)."""
    from urllib.parse import quote
    for variant in _rider_name_variants(name):
        for title in (f"{variant} (motorcycle racer)", variant):
            try:
                r = requests.get("https://en.wikipedia.org/api/rest_v1/page/summary/" + quote(title.replace(" ", "_")),
                                 headers=_WIKI_HEADERS, timeout=4)
                if not r.ok:
                    continue
                data = r.json()
                text = (str(data.get("description", "")) + " " + str(data.get("extract", ""))[:300]).lower()
                if not any(w in text for w in ("motorcycle", "motogp", "grand prix")):
                    continue
                image = (data.get("thumbnail") or data.get("originalimage") or {}).get("source")
                if image:
                    return image
            except Exception:
                continue
    return None


def get_rider_image(name):
    """Rider photo: local file in dashboard/assets/riders (exact -> any name order -> fuzzy),
    then the rider's Wikipedia photo, else None (a placeholder is drawn)."""
    if not name or str(name).strip().lower() in {"", "nan", "none"}:
        return None
    for key in (normalize_rider_name(name), _name_key(name)):
        if key in RIDER_IMAGE_MAP:
            return RIDER_IMAGE_MAP[key]
    close = difflib.get_close_matches(_name_key(name), _RIDER_KEY_LIST, n=1, cutoff=0.82)
    if close:
        return RIDER_IMAGE_MAP[close[0]]
    return wiki_rider_photo(str(name))


def image_src(image):
    """<img src> value for a local file (base64) or a web URL."""
    if image is None:
        return None
    text = str(image)
    if text.startswith(("http://", "https://", "data:")):
        return text
    try:
        path = Path(image)
        if path.exists():
            mime = {".png": "image/png", ".webp": "image/webp", ".svg": "image/svg+xml"}.get(path.suffix.lower(), "image/jpeg")
            return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"
    except Exception:
        pass
    return None


def rider_placeholder(name, height=240):
    initials = "".join(w[0] for w in str(name).split()[:2]).upper() or "MG"
    st.markdown(
        f"<div style='height:{height}px;display:flex;flex-direction:column;align-items:center;justify-content:center;"
        f"border-radius:14px;border:1px solid rgba(255,255,255,.12);"
        f"background:linear-gradient(135deg,#2a1822,#12131a);'>"
        f"<div style='font:800 3.2rem Barlow Condensed,sans-serif;color:#e32645;font-style:italic'>{html.escape(initials)}</div>"
        f"<div style='font-size:.8rem;color:#aeb4c2;margin-top:4px'>Rider photo not available</div></div>",
        unsafe_allow_html=True)


def show_rider_photo(name, height=240, caption=None):
    """st.image for the rider, or a neat initials placeholder if no photo exists."""
    img = get_rider_image(name)
    if img is not None:
        try:
            st.image(str(img), caption=caption, **STRETCH)
            return
        except Exception:
            pass
    rider_placeholder(name, height)
    if caption:
        st.caption(caption)


# Brand colours for logo placeholders (used when no logo image exists).
CONSTRUCTOR_COLORS = {"ducati": "#d6001c", "ktm": "#ff6600", "aprilia": "#41bfa2", "yamaha": "#1f3fbf",
                      "honda": "#e30613", "suzuki": "#1d5fbf", "gasgas": "#c8102e", "cfmoto": "#0089cf"}


def _slug(text):
    text = unicodedata.normalize("NFKD", str(text))
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", "_", text).strip("_")


def _local_asset(folder, name):
    """Find assets/<folder>/<name>.(png|jpg|jpeg|webp|svg), matching loosely on the name."""
    directory = ASSETS_DIR / folder
    if not directory.is_dir():
        return None
    files = {_slug(p.stem): p for p in directory.iterdir()
             if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".svg")}
    key = _slug(name)
    if key in files:
        return files[key]
    for stem, path in files.items():          # 'ducati' matches 'ducati_lenovo_team'
        if stem and (stem in key or key in stem):
            return path
    close = difflib.get_close_matches(key, list(files), n=1, cutoff=0.75)
    return files[close[0]] if close else None


def team_brand(team_name, constructor=None):
    text = f"{team_name} {constructor or ''}".lower().replace(" ", "")
    return next((b for b in CONSTRUCTOR_COLORS if b in text), None)


def get_team_logo(team_name, constructor=None):
    """Team logo: assets/teams -> assets/constructors (bike brand) -> Wikimedia Commons -> None."""
    for folder, name in (("teams", team_name), ("logos", team_name), ("constructors", constructor or ""),
                         ("constructors", team_brand(team_name, constructor) or "")):
        if name:
            found = _local_asset(folder, name)
            if found:
                return found
    return get_commons_logo(team_logo_search_name(team_name))


def logo_badge_html(name, constructor=None, height=70):
    brand = team_brand(name, constructor)
    color = CONSTRUCTOR_COLORS.get(brand, "#e32645")
    initials = "".join(w[0] for w in str(name).split()[:3] if w[:1].isalnum()).upper() or "MG"
    return (f"<div style='height:{height}px;display:flex;align-items:center;justify-content:center;gap:10px;"
            f"background:linear-gradient(135deg,{color}33,#11131b);border:1px solid {color}88;border-radius:12px;"
            f"color:white;font-weight:900;font-size:1.15rem;letter-spacing:1px'>{html.escape(initials)}"
            f"<span style='font-size:.7rem;font-weight:700;color:#c9cdd8;letter-spacing:.5px'>"
            f"{html.escape((brand or '').upper())}</span></div>")


def show_team_logo(team_name, constructor=None, width=115):
    logo = get_team_logo(team_name, constructor)
    if logo is not None:
        try:
            st.image(str(logo), width=width)
            return True
        except Exception:
            pass
    st.markdown(logo_badge_html(team_name, constructor), unsafe_allow_html=True)
    return False


def asset_check_panel(df):
    """Developer panel: which riders / teams / circuits have local image files."""
    def has_local_rider(n):
        return any(k in RIDER_IMAGE_MAP for k in (normalize_rider_name(n), _name_key(n))) or bool(
            difflib.get_close_matches(_name_key(n), _RIDER_KEY_LIST, n=1, cutoff=0.82))
    latest = df[df["season_year"] == df["season_year"].max()] if "season_year" in df.columns else df
    riders = sorted(latest["rider_name"].dropna().unique()) if "rider_name" in latest else []
    teams = sorted(latest["team_name"].dropna().unique()) if "team_name" in latest else []
    circuits = sorted(df["circuit_name"].dropna().unique()) if "circuit_name" in df else []
    miss_r = [r for r in riders if not has_local_rider(r)]
    miss_t = [t for t in teams if not (_local_asset("teams", t) or _local_asset("logos", t))]
    miss_c = [c for c in circuits if not _local_asset("circuits", c)]
    a, b, c = st.columns(3)
    a.metric("Riders with local photo", f"{len(riders) - len(miss_r)}/{len(riders)}")
    b.metric("Teams with local logo", f"{len(teams) - len(miss_t)}/{len(teams)}")
    c.metric("Circuits with local photo", f"{len(circuits) - len(miss_c)}/{len(circuits)}")
    st.markdown(
        f"Assets folder: `{ASSETS_DIR}`. Missing items are filled automatically from Wikipedia / Wikimedia Commons "
        "when online, otherwise a neat placeholder is shown. To make every image work offline, add files named like this:\n"
        "- Riders: `riders/Francesco_Bagnaia.png` (any name order works)\n"
        "- Teams: `teams/Ducati_Lenovo_Team.png` · Manufacturers: `constructors/Ducati.png`\n"
        "- Circuits: `circuits/mugello_circuit.jpg` and `circuits/mugello_circuit_layout.png`")
    if miss_r:
        st.markdown("**Riders (latest season) without a local photo:** " + ", ".join(miss_r))
    if miss_t:
        st.markdown("**Teams (latest season) without a local logo:** " + ", ".join(miss_t))
    if miss_c:
        st.markdown("**Circuits without a local photo:** " + ", ".join(miss_c))


def fmt(value):
    try:
        return f"{float(value):,.0f}"
    except (TypeError, ValueError):
        return "0"

def metric_or_zero(df, column, operation="sum"):
    if column not in df.columns or df.empty:
        return 0
    values = pd.to_numeric(df[column], errors="coerce")
    if operation == "mean":
        return values.mean()
    if operation == "nunique":
        return df[column].nunique()
    return values.sum()

def show_table(df, columns=None):
    if df is None or df.empty:
        st.info("No records are available for this selection.")
    else:
        if columns:
            columns = [c for c in columns if c in df.columns]
            df = df[columns]
        st.dataframe(df, **STRETCH, hide_index=True)

def add_download_csv(df, filename, label="Download CSV"):
    if df is not None and not df.empty:
        st.download_button(
            label,
            data=df.to_csv(index=False).encode("utf-8-sig"),
            file_name=filename,
            mime="text/csv"
        )

def chart_explanation(fig):
    """Create a plain-English reading guide from the Plotly chart type and axis labels."""
    trace_types = {getattr(trace, "type", "") for trace in fig.data}
    title = str(getattr(fig.layout.title, "text", "") or "").strip()
    x_title = str(getattr(fig.layout.xaxis.title, "text", "") or "horizontal axis").strip()
    y_title = str(getattr(fig.layout.yaxis.title, "text", "") or "vertical axis").strip()
    scene = getattr(fig.layout, "scene", None)
    x3 = str(getattr(getattr(scene, "xaxis", None), "title", None).text or "X axis") if scene else ""
    y3 = str(getattr(getattr(scene, "yaxis", None), "title", None).text or "Y axis") if scene else ""
    z3 = str(getattr(getattr(scene, "zaxis", None), "title", None).text or "Z axis") if scene else ""
    trace = fig.data[0] if fig.data else None
    marker = getattr(trace, "marker", None) if trace else None
    has_size = marker is not None and getattr(marker, "size", None) is not None
    has_color = marker is not None and getattr(marker, "color", None) is not None

    if "scatter3d" in trace_types or "surface" in trace_types:
        return (f"How to read: X = {x3}; Y = {y3}; Z = {z3}. "
                "Each point or surface represents a combination of these values. Rotate the chart to compare patterns from different angles.")
    if "scatter" in trace_types and any("lines" in str(getattr(t, "mode", "")) for t in fig.data):
        return f"How to read: follow the line across {x_title}. Rising sections indicate an increase in {y_title}; falling sections indicate a decrease. Hover for exact values."
    if "scatter" in trace_types:
        extra = []
        if has_size:
            extra.append("larger markers represent a higher value for the size metric")
        if has_color:
            extra.append("marker colour distinguishes categories or indicates the selected colour metric")
        detail = "; ".join(extra)
        return (f"How to read: compare {x_title} (horizontal axis) with {y_title} (vertical axis). "
                "Each point represents a rider, team, circuit, or data record. " +
                (detail.capitalize() + ". " if detail else "") +
                "Hover over a point for its detailed values.")
    if "pie" in trace_types or "pie" in trace_types:
        return "How to read: each slice represents a category's share of the total. Larger slices mean a larger proportion; hover to see values and percentages."
    if "bar" in trace_types:
        return f"How to read: compare the bar lengths/heights using {x_title} and {y_title}. Longer or taller bars indicate larger values. Hover for exact figures."
    if "histogram" in trace_types:
        return "How to read: bars group results into value ranges. Taller bars show ranges that occur more frequently; use this to see the distribution of results."
    if "box" in trace_types:
        return "How to read: the box shows the middle 50% of results, the line inside is the median, and whiskers/points show spread and possible unusual results. Compare groups to see consistency."
    if "heatmap" in trace_types:
        return "How to read: each cell is one row/column combination; its colour (and number) shows the value. Compare colours across a row or down a column to spot patterns."
    if "scatter" in trace_types:
        return f"How to read: compare {x_title} with {y_title}; points closer together have more similar values."
    if "waterfall" in trace_types:
        return "How to read: each step shows how a change adds to or subtracts from the running total. Positive steps increase the total; negative steps decrease it."
    if "indicator" in trace_types:
        return "How to read: the gauge shows the model's estimated score on its displayed scale. Treat it as an estimate, not a guaranteed race result."
    if "surface" in trace_types:
        return "How to read: the surface colour and height show how the measured value changes across the two dimensions. Hover and rotate to inspect individual areas."
    if "treemap" in trace_types:
        return "How to read: each rectangle represents a category, and its area is proportional to the value being displayed. Larger rectangles represent larger totals."
    return "How to read: compare the displayed categories and values. Hover over chart elements to see additional details."


def embed_html(markup, height):
    """Render static HTML/JS (e.g. the MYT clock) across Streamlit versions.

    st.components.v1.html is deprecated in new Streamlit releases, so use
    st.iframe when it exists and fall back to the old API otherwise.
    """
    try:
        if hasattr(st, "iframe"):
            st.iframe(markup, height=height)
        else:
            import streamlit.components.v1 as components
            components.html(markup, height=height, scrolling=False)
    except Exception:
        pass  # the clock is decorative; never let it stop the Live Timing tab


# =========================================================
# CHART GUIDES  (plain-language "how to read" + "why it matters" for every chart)
# =========================================================
CHART_GUIDES = {
    # ---- Latest Results
    "latest_rider_wins": ("Each bar is one rider. Bar length = number of wins in the 2026 latest-results data; colour = podiums (brighter = more podiums).",
                          "Shows who is dominating the current season at a glance."),
    "latest_team_podiums": ("Each bar is a team. Longer bar = more podium finishes (top 3) in 2026.",
                            "Tells us which teams are turning speed into trophies this season."),
    "latest_constructor_podiums": ("Each slice is a manufacturer (Ducati, KTM, Aprilia…). Bigger slice = bigger share of all 2026 podiums.",
                                   "A quick test of manufacturer dominance: one huge slice means one bike brand is clearly ahead."),
    # ---- Home
    "home_points_season": ("Each bar is one season. Bar height = total championship points scored by all riders that season.",
                           "Seasons with more races (and Sprint races from 2023) give more points, so taller bars usually mean a bigger calendar, not just better riders."),
    "home_race_sprint": ("The ring is split into Race (RAC) and Sprint (SPR) entries. Bigger part = more records of that session type.",
                         "Sprint races were introduced in 2023, so they add a second result every weekend in recent seasons."),
    "home_rider_bubble": ("Each bubble is a rider. Right = more race starts, higher = more points, bigger and brighter bubble = more podiums.",
                          "Riders in the top-left score many points from few starts (very efficient); bottom-right riders started a lot but scored little."),
    "home_top10": ("Each bar is one of the 10 highest-scoring riders 2020–2026. Bar length = total points; colour = podium count.",
                   "The all-time leaderboard of the dataset: who has been the most successful rider over seven seasons."),
    "home_constructor": ("Each bar is a manufacturer. Taller bar = more total championship points.",
                         "Shows which bike brand has been strongest overall — useful context for the prediction model, which uses constructor as an input."),
    "home_circuit_entries": ("Each bar is a circuit. Longer bar = more rider results recorded there.",
                             "Circuits that appear every season have more data, so analysis for them is more reliable."),
    "home_finish_dist": ("Each bar is a finishing position (1 = winner). Bar height = how many results ended in that position.",
                         "Bars are roughly even because every race has one P1, one P2 and so on; shorter bars at the back show riders who crashed or retired (DNF)."),
    "home_entries_season": ("For each season, the two bars compare Race and Sprint entries.",
                            "Sprint bars appear from 2023 onwards — this shows the format change in MotoGP history."),
    "home_podium_trend": ("The line follows the number of podium finishes (top 3) per season. Higher point = more podiums that season.",
                          "Podium count grows with the number of races and Sprints, so it also reflects calendar size."),
    "home_points_vs_pos": ("Each bubble is a top rider. Left = better average finish (P1 is best), higher = more points, bigger = more starts.",
                           "The best riders sit in the top-left: they finish near the front AND have scored the most points."),
    "home_records_season": ("The filled line shows how many data records exist for each season.",
                            "Proves the Big Data side of the project: it shows how much data was collected and processed per season."),
    "home_session_comp": ("Each bar is a season; the coloured blocks show how many records are Race, Sprint or other session types.",
                          "Shows the make-up of the dataset that goes into the Hive data warehouse."),
    "home_top_circuits": ("Each bar is a circuit. Longer bar = more records from that circuit.",
                          "Shows where most of our data comes from."),
    "home_completeness": ("Each bar is a key data field. 100% = no missing values in that field.",
                          "A data-quality check: high completeness means the analysis and the ML model are built on reliable data."),
    "live_gap": ("Each bar is a rider in the top 10. Bar length = seconds behind the leader (P1). Short green bars are close to the leader; long red bars are far behind.",
                 "Shows how tight the race is: many short bars = a close battle, one long gap = a runaway leader."),
    "team_animated": ("Press ▶ Play: the bars race through the seasons. Each bar is a team; longer = more points that season.",
                      "Shows how the balance of power between teams changed from 2020 to 2026."),
    "live_team_best": ("Each bar is a team. Bar length = best position of that team's riders in this snapshot (shorter = better, 1 = leading).",
                       "A quick view of which teams are fighting at the front of this session."),
    # ---- Rider page
    "rider_points_trend": ("The line follows the selected rider's points season by season. Going up = better season.",
                           "Shows whether the rider is improving, peaking or declining over the years."),
    "rider_wins_podiums": ("For each season, the two bars compare wins (P1) and podiums (top 3).",
                           "Wins show peak speed; podiums show consistency at the front."),
    "rider_radar": ("Each corner is one KPI (points, podiums, wins, top-10s, entries). The further the shape reaches out, the stronger the rider in that KPI. Values are scaled 0–100 against the rider's own largest KPI so they fit one chart.",
                    "A one-look 'player card' of the rider's strengths."),
    "rider_box": ("The box holds the middle 50% of the rider's finishing positions; the line inside is the typical (median) finish; dots are individual races. Lower = better.",
                  "A short box near the bottom means a consistent front-runner; a tall box means results go up and down a lot."),
    "rider_hist": ("Each bar is a range of finishing positions. Taller bar = the rider finished there more often.",
                   "Shows the rider's most common finishing position."),
    "rider_speed": ("The line shows the rider's average race speed (km/h) per season.",
                    "Speed depends on the bike and the circuits on the calendar, so compare it together with points."),
    "rider_circuits": ("Each bar is a circuit. Longer bar = more points scored by this rider at that circuit.",
                       "Reveals the rider's favourite tracks — useful when predicting a specific circuit."),
    "rider_animation": ("Press ▶ Play. The 🏍️ moves race by race; its height is the finishing position (P1 at the top). The dotted grey line is the full path.",
                        "Tells the rider's career story in motion: you can see good streaks and bad spells."),
    "rider_3d": ("Three directions: X (left–right) = race number in time order, Y (depth) = season, Z (up–down) = finishing position, with P1 at the TOP. Colour: green = good finish, red = poor finish. Bigger dot = more points.",
                 "Combines time, season and result in one view: a line that stays high and green means the rider was consistently at the front."),
    "rider_surface": ("A 3D 'landscape'. X = season, Y = circuit, height = average finishing position (P1 at the top). Green peaks = strong results; red valleys = weak results.",
                      "Shows where AND when the rider performs best, e.g. a green ridge along one circuit means that track suits the rider every year."),
    # ---- Team page
    "team_ranking": ("Each bar is a team. Longer bar = more championship points in the selected season(s).",
                     "The team championship table in chart form."),
    "team_trend": ("Each line is one team. Follow a line left to right to see its points per season.",
                   "Shows rising teams (line going up) and fading teams (line going down)."),
    "team_treemap": ("Each rectangle is a team. Bigger rectangle = bigger share of total points.",
                     "A quick look at how points are shared: a few big blocks means a few teams dominate."),
    "team_bubble": ("Each bubble is a team. Right = more rider entries, higher = more points, bigger = more points.",
                    "Teams higher than others with a similar number of entries are more efficient at scoring."),
    # ---- Constructor
    "constructor_ranking": ("Each bar is a manufacturer. Taller bar = more total points.",
                            "Which bike brand has been the strongest 2020–2026."),
    "constructor_pareto": ("Bars = points per manufacturer (biggest first). The line = running total in % (right axis). Where the line passes 80% shows how many brands earn most of the points.",
                           "The Pareto (80/20) rule: if 2 brands reach 80%, the championship is concentrated in very few manufacturers."),
    # ---- Race results
    "results_timeline": ("Each point is a race date; height = total points awarded in the filtered results on that day.",
                         "Shows the rhythm of the calendar and which race days are included in the filter."),
    "results_session_pie": ("Ring split by session type in the filtered results.",
                            "Shows how much of the filtered data is Race vs Sprint."),
    # ---- Circuit page
    "circuit_compare": ("Each bar is a circuit in the selected season. Longer bar = more results recorded; colour = average finishing position of the riders there.",
                        "Compares how much data and what kind of results each circuit produced."),
    "circuit_3d": ("Each ball is a circuit. X = number of results recorded, Y = average race speed (km/h), Z (up–down) = average finishing position, with lower numbers at the TOP. Bigger ball = more points awarded there.",
                   "Separates fast circuits (high Y) from slower, twisty ones (low Y). Rotate the chart to look at the speed axis head-on."),
    "circuit_speed_surface": ("A 3D landscape. X = season, Y = circuit, height and colour = average race speed (km/h). Hot colours/peaks = fast circuits.",
                              "Shows which tracks are the fastest and whether speeds changed between seasons (new bikes, track changes, weather)."),
    "circuit_animation": ("Press ▶ Play to move through the seasons. Each bubble is a circuit: right = faster, higher = better average finish, bigger = more results.",
                          "Shows how circuits move between seasons and which ones appear or disappear from the calendar."),
    # ---- Trend
    "trend_line": ("The line shows total championship points per season.",
                   "The overall growth of the championship (more races and Sprints = more points)."),
    "trend_area": ("Same data as above; the filled area emphasises the total size of each season.",
                   "Makes the jump after Sprint races were added (2023) easy to see."),
    "trend_waterfall": ("Each bar is the CHANGE from the previous season: green/up = more points than the year before, red/down = fewer.",
                        "Explains WHY the total moved, season by season."),
    # ---- Prediction
    "pred_gauge": ("The needle shows the model's estimated chance (0–100%) that this rider finishes in the Top 10. Above 50% = the model says 'likely Top 10'.",
                   "A probability, not a promise — like a weather forecast for the race."),
    "pred_grid": ("Each bar is a rider. Bar length = estimated chance of a Top-10 finish. The dashed line is 50%.",
                  "A predicted 'top-10 ranking' of the whole grid for the chosen circuit and session."),
    # ---- ML
    "ml_importance_input": ("Each bar is one input the model uses. Longer bar = the model relies on it more when deciding Top 10 or not.",
                            "Explains the model: it shows WHAT the prediction is based on (e.g. past results matter more than the circuit)."),
    "ml_importance_feature": ("The 15 most influential individual features. Names like 'rider_name_X' mean 'is the rider X'.",
                              "Gives a detailed look inside the decision tree."),
    # ---- Evaluation
    "eval_validation": ("For each metric, the four coloured bars compare the four algorithms. Taller = better.",
                        "This is how the best model was chosen: Decision Tree has the best balance (accuracy and F1)."),
    "eval_test": ("Each bar is one metric of the final model on 2026 data it had never seen.",
                  "The honest test: it shows how the model would perform on new races."),
    "eval_confusion": ("Rows = what really happened, columns = what the model predicted. Top-left and bottom-right are correct predictions; the other two cells are mistakes.",
                       "Shows what kind of mistakes the model makes (missing a Top-10 vs. a false alarm)."),
    "eval_roc": ("The curve shows the trade-off between catching real Top-10 finishes (up) and false alarms (right). The closer the curve hugs the top-left corner, the better; the dashed diagonal is random guessing.",
                 "AUC is the area under the curve: 0.5 = guessing, 1.0 = perfect."),
}


THREE_D_GUIDES = {"rider_3d", "rider_surface", "circuit_3d", "circuit_speed_surface"}


def insight_text(builder):
    """Compute a one-line data insight; never let it break the page."""
    try:
        return builder()
    except Exception:
        return None


def show_chart_guide(guide=None, fig=None, insight=None):
    """Plain-language explanation under a chart, so any reader (or FYP panel)
    can understand it without prior knowledge."""
    how, why = CHART_GUIDES.get(guide, (None, None)) if guide else (None, None)
    if how is None and fig is not None:
        how = chart_explanation(fig).replace("How to read: ", "", 1)
    parts = []
    if how:
        parts.append(f'<div><span class="mg-guide-tag">📖 How to read</span>{html.escape(how)}</div>')
    if why:
        parts.append(f'<div><span class="mg-guide-tag why">🎯 Why it matters</span>{html.escape(why)}</div>')
    if insight:
        parts.append(f'<div><span class="mg-guide-tag insight">💡 Insight from the data</span>{html.escape(insight)}</div>')
    if parts:
        st.markdown('<div class="mg-guide">' + "".join(parts) + "</div>", unsafe_allow_html=True)
    if guide in THREE_D_GUIDES:
        with st.expander("🧊 First time reading a 3D chart? 4 quick steps"):
            st.markdown(
                "1. **Find the three axes.** Left–right, front–back and up–down each show a different measure "
                "(the labels are written on the chart and in *How to read* above).\n"
                "2. **Move it.** Drag with the mouse to rotate, scroll to zoom, double-click to reset the view.\n"
                "3. **Hover any point** to see the exact rider/circuit, season and values.\n"
                "4. **Look for patterns, not single points:** clusters, ridges and colour changes tell the story. "
                "A 3D chart lets us see three measures at the same time instead of needing three separate 2D charts."
            )


def friendly_error(title, what_happened, what_to_do=None, error=None, kind="warning"):
    """User-friendly error card: what happened, what it means, what to do.
    The raw technical error is kept in a collapsed box for the developer."""
    icon = {"warning": "⚠️", "error": "🛑", "info": "ℹ️"}.get(kind, "⚠️")
    body = f'<div class="mg-alert {kind}"><div class="mg-alert-title">{icon} {html.escape(title)}</div>'
    body += f'<div class="mg-alert-text">{html.escape(what_happened)}</div>'
    if what_to_do:
        body += f'<div class="mg-alert-text"><b>What you can do:</b> {html.escape(what_to_do)}</div>'
    body += "</div>"
    st.markdown(body, unsafe_allow_html=True)
    if error is not None:
        with st.expander("Technical details (for the developer)"):
            st.code(f"{type(error).__name__}: {error}", language=None)


def page_intro(question, how_to_use):
    """Short 'what does this page answer?' banner for first-time visitors."""
    st.markdown(
        f'<div class="mg-intro"><div><span class="mg-guide-tag">❓ This page answers</span>{html.escape(question)}</div>'
        f'<div><span class="mg-guide-tag why">🧭 How to use</span>{html.escape(how_to_use)}</div></div>',
        unsafe_allow_html=True)


def standard_chart(fig, height=430, guide=None, insight=None):
    fig.update_layout(
        height=height,
        margin=dict(l=20, r=20, t=65, b=20),
        legend_title_text=""
    )
    try:  # keep long rider / team names fully visible on the axes
        fig.update_xaxes(automargin=True)
        fig.update_yaxes(automargin=True)
    except Exception:
        pass
    st.plotly_chart(fig, **STRETCH, theme=None)
    show_chart_guide(guide, fig, insight)




@st.cache_data(ttl=86400, show_spinner=False)
def get_circuit_images(circuit_name):
    """Resolve a real circuit photograph and track-layout image.

    Uses local assets first, then Wikipedia article thumbnails, then Wikimedia
    Commons search. Images are never fabricated. A missing image is reported
    clearly in the Circuit Gallery UI.
    """
    import re
    from urllib.parse import quote

    name = re.sub(r"\s+", " ", str(circuit_name)).strip()
    if not name:
        return None, None

    # Local images make the gallery faster and allow offline display once cached.
    slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    local_dir = ASSETS_DIR / "circuits"
    photo_local = next((local_dir / f"{slug}{ext}" for ext in (".jpg", ".jpeg", ".png", ".webp")
                        if (local_dir / f"{slug}{ext}").exists()), None)
    layout_local = next((local_dir / f"{slug}_layout{ext}" for ext in (".jpg", ".jpeg", ".png", ".webp")
                         if (local_dir / f"{slug}_layout{ext}").exists()), None)
    photo_url = str(photo_local) if photo_local else None
    layout_url = str(layout_local) if layout_local else None
    if photo_url and layout_url:
        return photo_url, layout_url

    headers = {
        "User-Agent": "MotoGP-FYP-Dashboard/1.2 (educational university project; image attribution shown)"
    }
    aliases = {
        "circuito de jerez": ["Circuito de Jerez Angel Nieto", "Jerez circuit"],
        "jerez": ["Circuito de Jerez Angel Nieto", "Jerez circuit"],
        "mandalika": ["Mandalika International Street Circuit"],
        "buriram": ["Chang International Circuit Buriram"],
        "chang international circuit": ["Chang International Circuit Buriram"],
        "cota": ["Circuit of the Americas Austin"],
        "circuit of the americas": ["Circuit of the Americas Austin"],
        "silverstone": ["Silverstone Circuit"],
        "sachsenring": ["Sachsenring"],
        "assen": ["TT Circuit Assen"],
        "motegi": ["Mobility Resort Motegi", "Twin Ring Motegi"],
        "phillip island": ["Phillip Island Grand Prix Circuit"],
        "sepang": ["Sepang International Circuit"],
        "mugello": ["Mugello Circuit"],
        "misano": ["Misano World Circuit Marco Simoncelli"],
        "valencia": ["Circuit Ricardo Tormo Valencia"],
        "aragon": ["MotorLand Aragon"],
        "le mans": ["Bugatti Circuit Le Mans"],
        "red bull ring": ["Red Bull Ring Spielberg"],
        "losail": ["Lusail International Circuit"],
        "qatar": ["Lusail International Circuit"],
        "portimao": ["Algarve International Circuit Portimao"],
        "barcelona": ["Circuit de Barcelona-Catalunya"],
        "catalunya": ["Circuit de Barcelona-Catalunya"],
        "kymiring": ["KymiRing"],
        "termas": ["Termas de Rio Hondo circuit"],
        "rio hondo": ["Termas de Rio Hondo circuit"],
        "istanbul": ["Istanbul Park"],
        "brno": ["Automotodrom Brno"],
    }
    lowered = name.lower()
    search_names = list(aliases.get(lowered, []))
    if not search_names:  # dataset names vary ("Autodromo del Mugello") -> substring match
        for key, values in aliases.items():
            if key in lowered or lowered in key:
                search_names = list(values)
                break
    if name not in search_names:
        search_names.append(name)

    def wikipedia_photo(title):
        # Try multiple article-title candidates because dataset names vary.
        for candidate in search_names:
            try:
                url = "https://en.wikipedia.org/api/rest_v1/page/summary/" + quote(candidate.replace(" ", "_"))
                response = requests.get(url, headers=headers, timeout=5)
                if response.ok:
                    data = response.json()
                    image = (data.get("originalimage") or data.get("thumbnail") or {}).get("source")
                    if image:
                        return image
            except Exception:
                continue
        return None

    def commons_search(query, limit=20):
        params = {
            "action": "query", "format": "json", "generator": "search",
            "gsrsearch": query, "gsrnamespace": 6, "gsrlimit": limit,
            "prop": "imageinfo", "iiprop": "url", "iiurlwidth": 1400,
        }
        try:
            response = requests.get("https://commons.wikimedia.org/w/api.php", params=params,
                                    headers=headers, timeout=5)
            response.raise_for_status()
            pages = (response.json().get("query") or {}).get("pages") or {}
            found = []
            for item in pages.values():
                info = (item.get("imageinfo") or [{}])[0]
                url = info.get("thumburl") or info.get("url")
                title = item.get("title", "")
                if url and title:
                    found.append((title, url))
            return found
        except Exception:
            return []

    def best_match(items, kind):
        def score(item):
            title = item[0].lower()
            score_value = sum(word in title for word in ("circuit", "track", "race", "motogp", "grand prix"))
            if kind == "photo":
                score_value -= 8 * any(word in title for word in ("map", "layout", "diagram", "logo", "flag"))
                score_value += 2 * any(word in title for word in ("aerial", "race", "grand prix"))
            else:
                score_value += 8 * any(word in title for word in ("map", "layout", "diagram"))
                score_value -= 6 * any(word in title for word in ("logo", "flag", "grandstand"))
            return score_value
        return sorted(items, key=score, reverse=True)[0][1] if items else None

    def wikipedia_layout():
        """Pick the layout/map file embedded in the circuit's Wikipedia article."""
        bad = ("logo", "flag", "icon", "symbol", "commons-logo", "wikidata", "ambox", "question")
        for candidate in search_names:
            try:
                r = requests.get("https://en.wikipedia.org/w/api.php", params={
                    "action": "query", "format": "json", "titles": candidate,
                    "prop": "images", "imlimit": 60, "redirects": 1}, headers=headers, timeout=5)
                pages = (r.json().get("query") or {}).get("pages") or {}
                files = [i["title"] for p in pages.values() for i in p.get("images", [])]
                files = [f for f in files if f.lower().endswith((".svg", ".png", ".jpg", ".jpeg"))
                         and not any(b in f.lower() for b in bad)]
                ranked = sorted(files, key=lambda f: -sum(w in f.lower() for w in
                                ("layout", "map", "circuit", "track", "motogp", "gp")))
                ranked = [f for f in ranked if any(w in f.lower() for w in ("layout", "map", "circuit", "track"))]
                if not ranked:
                    continue
                r2 = requests.get("https://en.wikipedia.org/w/api.php", params={
                    "action": "query", "format": "json", "titles": ranked[0],
                    "prop": "imageinfo", "iiprop": "url", "iiurlwidth": 1000}, headers=headers, timeout=5)
                for p in ((r2.json().get("query") or {}).get("pages") or {}).values():
                    info = (p.get("imageinfo") or [{}])[0]
                    if info.get("thumburl") or info.get("url"):
                        return info.get("thumburl") or info.get("url")
            except Exception:
                continue
        return None

    if not layout_url:
        layout_url = wikipedia_layout()

    if not photo_url:
        photo_url = wikipedia_photo(name)
    if not photo_url:
        photo_candidates = []
        for candidate in search_names:
            for suffix in ("MotoGP race circuit", "race track aerial", "circuit motorcycle racing"):
                photo_candidates.extend(commons_search(f'"{candidate}" {suffix}'))
            if photo_candidates:
                break
        photo_url = best_match(photo_candidates, "photo")

    if not layout_url:
        layout_candidates = []
        for candidate in search_names:
            for suffix in ("circuit map layout", "race track layout map", "circuit track map"):
                layout_candidates.extend(commons_search(f'"{candidate}" {suffix}'))
            if layout_candidates:
                break
        layout_url = best_match(layout_candidates, "layout")

    return photo_url, layout_url

# =========================================================
# LOAD HIVE AND MODEL
# =========================================================

try:
    with st.spinner("Loading MotoGP race analytics..."):
        season_df = load_hive_view("vw_season_performance")
        rider_df = load_hive_view("vw_rider_performance")
        constructor_df = load_hive_view("vw_constructor_performance")
        team_df = load_hive_view("vw_team_performance")
        circuit_df = load_hive_view("vw_circuit_performance")
        session_df = load_hive_view("vw_session_performance")
        raw_df = load_hive_results()
except Exception as error:
    friendly_error(
        "The race data could not be loaded",
        "The dashboard needs the MotoGP results data to draw its charts, but it could not read it. "
        "On Streamlit Cloud it reads the CSV files committed in the repository (data/processed/…); "
        "on your own computer it reads Apache Hive, and falls back to the same CSV files if Hive is not running.",
        "Check that data/processed/motogp_transformed_2020_2026.csv exists in the project, or start Hive and press "
        "↻ Refresh Dashboard Data in the sidebar.",
        error=error, kind="error")
    st.stop()

# =========================================================
# DATA PREPARATION
# =========================================================
# Optional columns: create them empty if the CSV/Hive table lacks them, so charts
# that use them are skipped instead of raising KeyError and cutting the page short.
for col in ["average_speed_kmh", "total_laps"]:
    if col not in raw_df.columns:
        raw_df[col] = np.nan
for col in ["position", "points", "season_year", "average_speed_kmh", "total_laps"]:
    if col in raw_df.columns:
        raw_df[col] = pd.to_numeric(raw_df[col], errors="coerce")

if "session_date" in raw_df.columns:
    raw_df["session_date"] = pd.to_datetime(raw_df["session_date"], errors="coerce")

valid_df = raw_df.copy()
if "session_id" in valid_df.columns:
    valid_df = valid_df[~valid_df["session_id"].isin(EXCLUDED_SESSION_IDS)]
if "position" in valid_df.columns:
    valid_df = valid_df[valid_df["position"].notna()]
if "season_year" in valid_df.columns:
    valid_df = valid_df[valid_df["season_year"].notna()]

# Build dashboard KPI views from the historical CSV in Cloud mode.
# This keeps charts functional even when the CSV is row-level data rather than Hive aggregates.
# Also used locally when Hive was unreachable and the loaders fell back to CSV
# (then the "views" are raw rows, not Hive aggregates).
HIVE_FELL_BACK = (not IS_CLOUD) and len(season_df) == len(raw_df)
if IS_CLOUD or HIVE_FELL_BACK:
    def _sum_or_count(frame, col, output):
        if col in frame.columns:
            return (output, col, "sum")
        return (output, "position", "count")

    if "season_year" in valid_df.columns:
        season_df = valid_df.groupby("season_year", as_index=False).agg(
            total_points=("points", "sum") if "points" in valid_df else ("position", "count"),
            total_entries=("position", "count") if "position" in valid_df else ("rider_name", "count")
        )
    if "rider_name" in valid_df.columns:
        rider_agg = {
            "total_points": ("points", "sum") if "points" in valid_df else ("rider_name", "count"),
            "total_entries": ("position", "count") if "position" in valid_df else ("rider_name", "count"),
        }
        if "position" in valid_df.columns:
            rider_agg["podium_finishes"] = ("position", lambda x: (x <= 3).sum())
            rider_agg["average_position"] = ("position", "mean")
        rider_df = valid_df.groupby("rider_name", as_index=False).agg(**rider_agg)
    if "constructor_name" not in valid_df.columns and "manufacturer" in valid_df.columns:
        valid_df["constructor_name"] = valid_df["manufacturer"]
        raw_df["constructor_name"] = raw_df["manufacturer"]
    if "constructor_name" in valid_df.columns:
        constructor_df = valid_df.groupby("constructor_name", as_index=False).agg(
            total_points=("points", "sum") if "points" in valid_df else ("position", "count"),
            total_entries=("position", "count") if "position" in valid_df else ("constructor_name", "count")
        )
    if "team_name" in valid_df.columns:
        team_df = valid_df.groupby("team_name", as_index=False).agg(
            total_points=("points", "sum") if "points" in valid_df else ("position", "count"),
            total_entries=("position", "count") if "position" in valid_df else ("team_name", "count")
        )
    if "circuit_name" in valid_df.columns:
        circuit_df = valid_df.groupby("circuit_name", as_index=False).agg(
            total_entries=("position", "count") if "position" in valid_df else ("circuit_name", "count"),
            total_points=("points", "sum") if "points" in valid_df else ("circuit_name", "count")
        )
    if "session_type" in valid_df.columns:
        session_df = valid_df.groupby("session_type", as_index=False).agg(
            total_entries=("position", "count") if "position" in valid_df else ("session_type", "count")
        )

# Normalize numeric fields in Hive aggregate views where available.
for frame in [season_df, rider_df, constructor_df, team_df, circuit_df, session_df]:
    for col in frame.columns:
        if col in ["season_year", "total_points", "total_entries", "total_riders",
                   "podium_finishes", "average_position"]:
            frame[col] = pd.to_numeric(frame[col], errors="coerce")

# =========================================================
# PREDICTION MODEL  (loaded independently: an ML error never stops the dashboard)
# =========================================================
MODEL_FEATURES_NUM = ["previous_position_mean", "previous_points_mean", "previous_top10_rate",
                      "previous_events_count", "has_previous_history", "season_year"]
MODEL_FEATURES_CAT = ["session_type", "rider_name", "constructor_name", "team_name", "circuit_name"]


def build_training_table(frame):
    """Same rider-history features the dashboard sends to the model, computed
    for every historical row using only that rider's EARLIER results."""
    need = {"rider_name", "session_type", "session_date", "position", "points", "season_year",
            "constructor_name", "team_name", "circuit_name"}
    if not need.issubset(frame.columns):
        raise ValueError("Missing columns for retraining: " + ", ".join(sorted(need - set(frame.columns))))
    d = frame.dropna(subset=["rider_name", "session_type", "position", "season_year"]).copy()
    d = d.sort_values(["rider_name", "session_type", "session_date"])
    d["points"] = pd.to_numeric(d["points"], errors="coerce").fillna(0)
    d["top_10"] = (d["position"] <= 10).astype(int)
    g = d.groupby(["rider_name", "session_type"], sort=False)
    d["previous_events_count"] = g.cumcount()
    d["previous_position_mean"] = g["position"].transform(lambda x: x.shift().expanding().mean()).fillna(0)
    d["previous_points_mean"] = g["points"].transform(lambda x: x.shift().expanding().mean()).fillna(0)
    d["previous_top10_rate"] = g["top_10"].transform(lambda x: x.shift().expanding().mean()).fillna(0)
    d["has_previous_history"] = (d["previous_events_count"] > 0).astype(int)
    for c in MODEL_FEATURES_CAT:
        d[c] = d[c].astype(str)
    return d


@st.cache_resource(show_spinner="Retraining the Decision Tree model for this environment...")
def retrain_model(_frame, cache_key):
    """Fallback when the saved .joblib was made with a different scikit-learn
    version. Retrains the same kind of model (Decision Tree, same features)."""
    from sklearn.compose import ColumnTransformer
    from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, roc_auc_score
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import OneHotEncoder
    from sklearn.tree import DecisionTreeClassifier

    d = build_training_table(_frame)
    X, y = d[MODEL_FEATURES_NUM + MODEL_FEATURES_CAT], d["top_10"]
    test_mask = d["season_year"] == d["season_year"].max()  # newest season = hold-out test
    if test_mask.all() or not test_mask.any() or y[~test_mask].nunique() < 2:
        test_mask = pd.Series(False, index=d.index)
    pipe = Pipeline([
        ("preprocess", ColumnTransformer(
            [("cat", OneHotEncoder(handle_unknown="ignore"), MODEL_FEATURES_CAT)],
            remainder="passthrough")),
        ("model", DecisionTreeClassifier(max_depth=8, min_samples_leaf=20, random_state=42)),
    ])
    metrics = {}
    if test_mask.any() and y[test_mask].nunique() == 2:
        pipe.fit(X[~test_mask], y[~test_mask])
        pred = pipe.predict(X[test_mask])
        prob = pipe.predict_proba(X[test_mask])[:, 1]
        yt = y[test_mask]
        metrics = {"Test season": int(d.loc[test_mask, "season_year"].max()),
                   "Accuracy": accuracy_score(yt, pred), "Precision": precision_score(yt, pred, zero_division=0),
                   "Recall": recall_score(yt, pred, zero_division=0), "F1-score": f1_score(yt, pred, zero_division=0),
                   "ROC-AUC": roc_auc_score(yt, prob)}
    pipe.fit(X, y)  # final model uses all seasons
    return pipe, metrics


model = None
model_load_error = None      # why the saved .joblib could not be used
model_source = "none"        # "saved" | "retrained" | "none"
retrain_metrics = {}
retrain_error = None
if MODEL_PATH.exists():
    try:
        model = load_model()
        model_source = "saved"
    except Exception as error:
        model_load_error = error
if model is None:
    try:
        model, retrain_metrics = retrain_model(valid_df, (len(valid_df), str(valid_df.get("session_date", pd.Series(dtype=str)).max())))
        model_source = "retrained"
    except Exception as error:
        retrain_error = error
        model = None


def model_status_notice():
    """Explain on the ML pages which model is in use, in plain language."""
    if model_source == "retrained":
        friendly_error(
            "Predictions are running on a freshly trained back-up model",
            ("The original saved model (best_model.joblib) was created with a different version of the scikit-learn "
             "library and cannot be opened by the version installed here. "
             if model_load_error is not None else
             "The saved model file (best_model.joblib) was not found. ")
            + "So that predictions keep working, the dashboard "
            "automatically trained the same type of model (Decision Tree, same inputs) on the same race data.",
            "Nothing for visitors to do. Developer: pin the scikit-learn version used for training in requirements.txt "
            "(e.g. scikit-learn==1.9.0) to use the original file again.",
            error=model_load_error, kind="info")


# =========================================================
# GLOBAL FILTERS / SIDEBAR
# =========================================================
st.sidebar.markdown(
    """
    <div class="motogp-brand">
        <div class="motogp-brand-title">🏁 MotoGP<br>Analytics Hub</div>
        <div class="motogp-brand-sub">RACE INSIGHTS  •  2020–2026</div>
        <div class="motogp-brand-line"></div>
    </div>
    """,
    unsafe_allow_html=True
)

st.sidebar.caption("EXPLORE THE DASHBOARD")
all_pages = [item for group_pages in PAGES.values() for item in group_pages]
if "current_dashboard_page" not in st.session_state:
    st.session_state["current_dashboard_page"] = "01. Home Dashboard"

for section, section_pages in PAGES.items():
    st.sidebar.markdown(
        f'<div class="nav-section">{section}</div>',
        unsafe_allow_html=True
    )
    for page_name in section_pages:
        page_number = page_name[:2].replace(".", "")
        if st.sidebar.button(
            page_name,
            key=f"nav_page_{page_number}",
            type="primary" if st.session_state["current_dashboard_page"] == page_name else "secondary",
            **STRETCH
        ):
            st.session_state["current_dashboard_page"] = page_name
            st.rerun()

page = st.session_state["current_dashboard_page"]

DATA_SOURCE_LABEL = "Repository CSV" if IS_CLOUD else ("CSV (Hive unreachable)" if HIVE_FELL_BACK else "Local Apache Hive")
MODEL_STATUS_LABEL = {"saved": "Ready (saved model)", "retrained": "Ready (auto-retrained)"}.get(model_source, "Not loaded")
st.sidebar.markdown(
    f"""
    <div class="sidebar-status">
        <b>PROJECT STATUS</b><br>
        🟢 Data source: {DATA_SOURCE_LABEL}<br>
        🧠 Prediction model: {MODEL_STATUS_LABEL}<br>
        🏁 {len(raw_df):,} historical race records
    </div>
    """,
    unsafe_allow_html=True
)
if st.sidebar.button("↻ Refresh Dashboard Data", key="refresh_hive_data", **STRETCH):
    st.cache_data.clear()
    st.rerun()


# Latest Results are loaded on demand (Home tab 3 and page 11), not during every
# dashboard startup. The historical pages never wait for these queries.
LATEST_VIEW_NAMES = {
    "rider": "vw_latest_rider_performance",
    "team": "vw_latest_team_performance",
    "constructor": "vw_latest_constructor_performance",
    "event": "vw_latest_event_performance",
    "session": "vw_latest_session_performance",
}


def _latest_kpi_from_rows(frame, group_cols):
    """Build a KPI view from row-level latest results (used when the Hive view
    is unavailable, or in Cloud mode where only the raw CSV is committed)."""
    group_cols = [c for c in group_cols if c in frame.columns]
    if frame.empty or not group_cols:
        return pd.DataFrame()
    work = frame.copy()
    if "position" in work.columns:
        pos = pd.to_numeric(work["position"], errors="coerce")
        work["_win"] = (pos == 1).astype(int)
        work["_podium"] = (pos <= 3).astype(int)
        work["_top10"] = (pos <= 10).astype(int)
        work["_pos"] = pos
        agg = dict(entries=("_pos", "size"), wins=("_win", "sum"), podiums=("_podium", "sum"),
                   top_10_finishes=("_top10", "sum"), best_position=("_pos", "min"),
                   average_position=("_pos", "mean"))
    else:
        work["_one"] = 1
        agg = dict(entries=("_one", "sum"))
    out = work.groupby(group_cols, as_index=False, dropna=False).agg(**agg)
    if "average_position" in out.columns:
        out["average_position"] = out["average_position"].round(2)
    sort_cols = [c for c in ["wins", "podiums", "entries"] if c in out.columns]
    return out.sort_values(sort_cols, ascending=False).reset_index(drop=True)


def get_latest_data():
    """Load Latest Results safely. Returns a dict; data['error'] is set on failure
    so the caller can show a message without stopping the rest of the page."""
    data = {"error": None, "raw": pd.DataFrame(), "valid": pd.DataFrame(), "views": {}}
    try:
        latest_raw = load_latest_results().copy()
    except Exception as error:
        data["error"] = error
        return data

    for col in ["season_year", "position", "rider_number", "total_laps", "top_speed"]:
        if col in latest_raw.columns:
            latest_raw[col] = pd.to_numeric(latest_raw[col], errors="coerce")
    if "session_date" in latest_raw.columns:
        latest_raw["session_date"] = pd.to_datetime(latest_raw["session_date"], errors="coerce")
    valid = (latest_raw[latest_raw["session_type"].isin(["RAC", "SPR"])].copy()
             if "session_type" in latest_raw.columns else latest_raw.copy())
    data["raw"], data["valid"] = latest_raw, valid

    fallback_groups = {
        "rider": ["rider_name"],
        "team": ["team_name"],
        "constructor": ["constructor_name"],
        "event": ["event_name", "circuit_name"],
        "session": ["session_type"],
    }
    expected = {
        "rider": {"rider_name", "wins", "podiums", "top_10_finishes"},
        "team": {"team_name"}, "constructor": {"constructor_name"},
        "event": {"event_name"}, "session": {"session_type"},
    }
    for key, view_name in LATEST_VIEW_NAMES.items():
        view = pd.DataFrame()
        if not IS_CLOUD:
            try:
                view = load_latest_view(view_name)
            except Exception:
                view = pd.DataFrame()
        # Cloud mode only has the raw CSV, so the "view" would just be the raw
        # table again. Build a real KPI summary instead.
        if view.empty or not expected[key].issubset(view.columns) or len(view) == len(latest_raw):
            view = _latest_kpi_from_rows(valid, fallback_groups[key])
        data["views"][key] = view
    return data


GP_POINTS = {1: 25, 2: 20, 3: 16, 4: 13, 5: 11, 6: 10, 7: 9, 8: 8, 9: 7, 10: 6, 11: 5, 12: 4, 13: 3, 14: 2, 15: 1}
SPRINT_POINTS = {1: 12, 2: 9, 3: 7, 4: 6, 5: 5, 6: 4, 7: 3, 8: 2, 9: 1}

CHART_GUIDES.update({
    "lr_standings": ("Each bar is a rider. Bar length = championship points calculated from the official MotoGP points scale (Grand Prix 25-20-16…, Sprint 12-9-7…). Colour = wins.",
                     "A live-style 2026 championship table built from the classification data (the API extract itself has no points)."),
    "lr_heatmap": ("Rows = riders (best first), columns = Grand Prix in calendar order. Each cell = finishing position in the main race; green = front, red = back, empty = did not finish / not classified.",
                   "One picture of the whole 2026 season: you can spot winning streaks, bad weekends and the most consistent riders."),
    "lr_h2h": ("Each line is one rider. Follow it from left to right through the season; higher on the chart = better finish (P1 at the top).",
               "A direct head-to-head battle between two riders across every round."),
    "lr_team_points": ("Each bar is a team. Bar length = calculated championship points of all its riders.",
                       "The 2026 team championship at a glance."),
})


def latest_points(df):
    """Official MotoGP scale applied to classified positions (RAC + SPR)."""
    pos = pd.to_numeric(df["position"], errors="coerce")
    sprint = df["session_type"].eq("SPR") if "session_type" in df.columns else pd.Series(False, index=df.index)
    return pd.Series(np.where(sprint, pos.map(SPRINT_POINTS), pos.map(GP_POINTS)), index=df.index).fillna(0)


def section_title(kicker, title, copy=""):
    st.markdown(
        f'<div class="lt-section-kicker">{html.escape(kicker)}</div>'
        f'<div class="lt-section-title">{html.escape(title)}</div>'
        + (f'<div class="lt-section-copy">{html.escape(copy)}</div>' if copy else ""),
        unsafe_allow_html=True)


def podium_steps_html(rows):
    """Three-step podium: P2 left, P1 centre (tallest), P3 right."""
    by_pos = {int(r["position"]): r for r in rows}
    steps = []
    for pos, height, medal in [(2, 150, "🥈"), (1, 190, "🥇"), (3, 120, "🥉")]:
        r = by_pos.get(pos)
        if r is None:
            steps.append('<div class="lr-step empty"></div>')
            continue
        name = html.escape(str(r.get("rider_name", "")))
        team = html.escape(str(r.get("team_name", "") or ""))
        brand = team_brand(r.get("team_name", ""), r.get("constructor_name", "")) or ""
        color = CONSTRUCTOR_COLORS.get(brand, "#e32645")
        src = image_src(get_rider_image(r.get("rider_name")))
        photo = (f'<img class="lr-photo" src="{html.escape(src)}" alt="{name}">' if src else
                 f'<div class="lr-photo lr-initials">{html.escape("".join(w[0] for w in name.split()[:2]).upper())}</div>')
        num = r.get("rider_number")
        num_html = f'<span class="lr-num">#{int(num)}</span>' if pd.notna(num) and str(num) not in ("", "nan") else ""
        steps.append(
            f'<div class="lr-step">{photo}<div class="lr-name">{medal} {name} {num_html}</div>'
            f'<div class="lr-team">{team}</div>'
            f'<div class="lr-block p{pos}" style="height:{height}px;border-top:4px solid {color}">'
            f'<span>P{pos}</span></div></div>')
    return '<div class="lr-podium">' + "".join(steps) + "</div>"


def render_latest_results(data, key_prefix="latest", compact=False):
    """Latest Results 2026 — shared by Home Dashboard (tab 2) and page 11."""
    if data["error"] is not None:
        friendly_error(
            "Latest 2026 results are not available",
            "This section shows the newest Sprint and Grand Prix classifications, but the latest-results data could not be found.",
            "On Streamlit Cloud commit data/raw/motogp_latest_results_2026.csv; on your computer load it into Hive. "
            "All historical pages still work.",
            error=data["error"], kind="info")
        return
    df = data["valid"].copy()
    views = data["views"]
    if df.empty or not {"rider_name", "position"}.issubset(df.columns):
        friendly_error("No completed 2026 sessions yet",
                       "The latest-results data has no classified Sprint or Grand Prix results to show.", kind="info")
        return
    df["position"] = pd.to_numeric(df["position"], errors="coerce")
    df["calc_points"] = latest_points(df)
    order_col = "session_date" if "session_date" in df.columns and df["session_date"].notna().any() else None
    ev_col = "event_name" if "event_name" in df.columns else ("event_id" if "event_id" in df.columns else None)

    # ---------- HERO: latest Grand Prix ----------
    recent = df.copy()
    if order_col:
        last_date = recent[order_col].max()
        if ev_col:
            last_event = recent.loc[recent[order_col] == last_date, ev_col].iloc[0]
            recent = recent[recent[ev_col] == last_event]
    main = recent[recent["session_type"] == "RAC"] if "session_type" in recent and (recent["session_type"] == "RAC").any() else recent
    first = main.sort_values("position").iloc[0]
    ev_name = str(first.get("event_name", "Latest Grand Prix"))
    circuit = str(first.get("circuit_name", "") or "")
    country = str(first.get("country", "") or "")
    when = pd.to_datetime(first.get(order_col)).strftime("%d %b %Y") if order_col and pd.notna(first.get(order_col)) else ""
    rounds = df[ev_col].nunique() if ev_col else 0
    st.markdown(
        f'<div class="lr-hero"><div class="lr-kicker">2026 SEASON · ROUND {rounds} · LATEST GRAND PRIX</div>'
        f'<div class="lr-title">{html.escape(ev_name)}</div>'
        f'<div class="lr-sub">{" · ".join(html.escape(x) for x in [circuit, country, when] if x and x != "nan")}</div></div>',
        unsafe_allow_html=True)
    pod = main[main["position"].between(1, 3)].sort_values("position").head(3)
    if not pod.empty:
        left, right = st.columns([3, 2])
        with left:
            st.markdown(podium_steps_html([r for _, r in pod.iterrows()]), unsafe_allow_html=True)
        with right:
            sprint = recent[(recent.get("session_type") == "SPR") & recent["position"].between(1, 3)].sort_values("position") \
                if "session_type" in recent else pd.DataFrame()
            gap_col = "gap_to_first" if "gap_to_first" in main.columns else None
            lines = []
            for _, r in pod.iterrows():
                gap = f" · {r[gap_col]}" if gap_col and pd.notna(r.get(gap_col)) and int(r["position"]) > 1 else ""
                lines.append(f"<b>P{int(r['position'])}</b> {html.escape(str(r['rider_name']))}"
                             f"<span class='lr-muted'>{html.escape(str(gap))}</span>")
            sprint_html = ""
            if not sprint.empty:
                sprint_html = ('<div class="lr-card-k" style="margin-top:14px">⚡ SPRINT PODIUM</div>' + "".join(
                    f"<div><b>P{int(r['position'])}</b> {html.escape(str(r['rider_name']))}</div>" for _, r in sprint.iterrows()))
            st.markdown(
                '<div class="lr-card"><div class="lr-card-k">🏁 GRAND PRIX RESULT</div>'
                + "".join(f"<div>{l}</div>" for l in lines) + sprint_html + "</div>", unsafe_allow_html=True)

    # ---------- SEASON KPI TILES ----------
    standings = df.groupby("rider_name", as_index=False).agg(
        points=("calc_points", "sum"), wins=("position", lambda x: int(((x == 1) & df.loc[x.index, "session_type"].eq("RAC")).sum()) if "session_type" in df else int((x == 1).sum())),
        podiums=("position", lambda x: int((x <= 3).sum())), top10=("position", lambda x: int((x <= 10).sum())),
        best=("position", "min"), avg=("position", "mean"), starts=("position", "size"))
    if "team_name" in df.columns:
        lt = (df.sort_values(order_col) if order_col else df).groupby("rider_name")["team_name"].last()
        standings["team_name"] = standings["rider_name"].map(lt)
    standings = standings.sort_values(["points", "wins"], ascending=False).reset_index(drop=True)
    standings.insert(0, "rank", standings.index + 1)
    leader = standings.iloc[0]
    winners = df[(df["position"] == 1) & (df["session_type"] == "RAC")] if "session_type" in df else df[df["position"] == 1]
    tiles = [("🏆", "Championship leader", str(leader["rider_name"]), f"{fmt(leader['points'])} pts"),
             ("🏁", "Grand Prix completed", fmt(rounds), f"{fmt(len(winners))} race winners"),
             ("🎖️", "Different GP winners", fmt(winners["rider_name"].nunique()), "this season"),
             ("👥", "Riders classified", fmt(df["rider_name"].nunique()),
              f"{fmt(int((df['session_type'] == 'SPR').sum()) if 'session_type' in df else 0)} sprint results")]
    st.markdown('<div class="lr-tiles">' + "".join(
        f'<div class="lr-tile"><div class="lr-tile-i">{i}</div><div class="lr-tile-k">{html.escape(k)}</div>'
        f'<div class="lr-tile-v">{html.escape(v)}</div><div class="lr-tile-s">{html.escape(s)}</div></div>'
        for i, k, v, s in tiles) + "</div>", unsafe_allow_html=True)

    # ---------- WINNERS GALLERY ----------
    if ev_col and not winners.empty:
        section_title("Every round", "🏆 2026 Grand Prix Winners", "One card per round, in calendar order.")
        w = winners.sort_values(order_col) if order_col else winners
        cards = []
        for rnd, (_, r) in enumerate(w.iterrows(), start=1):
            src = image_src(get_rider_image(r["rider_name"]))
            img = (f'<img src="{html.escape(src)}" alt="">' if src else
                   f'<div class="lr-mini-init">{html.escape("".join(x[0] for x in str(r["rider_name"]).split()[:2]).upper())}</div>')
            brand = team_brand(r.get("team_name", ""), r.get("constructor_name", "")) or ""
            cards.append(f'<div class="lr-win" style="border-top-color:{CONSTRUCTOR_COLORS.get(brand, "#e32645")}">'
                         f'<div class="lr-win-r">R{rnd}</div>{img}<div class="lr-win-e">{html.escape(str(r.get(ev_col, "")))}</div>'
                         f'<div class="lr-win-n">{html.escape(str(r["rider_name"]))}</div>'
                         f'<div class="lr-win-t">{html.escape(str(r.get("team_name", "") or ""))}</div></div>')
        st.markdown('<div class="lr-wins">' + "".join(cards) + "</div>", unsafe_allow_html=True)

    # ---------- STANDINGS ----------
    section_title("Championship", "📊 2026 Standings (calculated)",
                  "Points are calculated from the official MotoGP scale using each classified position; the API extract has no points column.")
    left, right = st.columns([3, 2])
    with left:
        table = standings.head(25).copy()
        table["avg"] = table["avg"].round(1)
        cols = ["rank", "rider_name", "team_name", "points", "wins", "podiums", "top10", "best", "avg", "starts"]
        table = table[[c for c in cols if c in table.columns]]
        st.dataframe(table, hide_index=True, height=560, **STRETCH, column_config={
            "rank": st.column_config.NumberColumn("#", width="small"),
            "rider_name": st.column_config.TextColumn("Rider"),
            "team_name": st.column_config.TextColumn("Team"),
            "points": st.column_config.ProgressColumn("Points", format="%d", min_value=0,
                                                      max_value=float(max(standings["points"].max(), 1))),
            "wins": st.column_config.NumberColumn("🥇 Wins"), "podiums": st.column_config.NumberColumn("🏆 Podiums"),
            "top10": st.column_config.NumberColumn("Top 10"), "best": st.column_config.NumberColumn("Best", format="P%d"),
            "avg": st.column_config.NumberColumn("Avg pos"), "starts": st.column_config.NumberColumn("Starts")})
    with right:
        top = standings.head(10).sort_values("points")
        standard_chart(px.bar(top, x="points", y="rider_name", orientation="h", text="points", color="wins",
                              color_continuous_scale=[[0, "#3a2030"], [.5, "#e32645"], [1, "#ffd23f"]],
                              labels={"points": "Points", "rider_name": "Rider", "wins": "Wins"}),
                       height=560, guide="lr_standings",
                       insight=insight_text(lambda: f"{leader['rider_name']} leads with {fmt(leader['points'])} points; "
                                                    f"gap to P2: {fmt(leader['points'] - standings.iloc[1]['points'])} points."))

    # ---------- SEASON HEATMAP ----------
    if ev_col and "session_type" in df.columns:
        section_title("Whole season in one view", "🔥 Finishing Position Heatmap — Rider × Grand Prix")
        races = df[df["session_type"] == "RAC"]
        ev_order = (races.groupby(ev_col)[order_col].min().sort_values().index.tolist() if order_col
                    else sorted(races[ev_col].dropna().unique()))
        riders_order = standings["rider_name"].head(22).tolist()
        hm = races.pivot_table(index="rider_name", columns=ev_col, values="position", aggfunc="min") \
            .reindex(index=riders_order, columns=ev_order)
        if not hm.empty:
            fig = px.imshow(hm, text_auto=".0f", aspect="auto", color_continuous_scale="RdYlGn_r", zmin=1, zmax=22,
                            labels={"x": "Grand Prix", "y": "Rider", "color": "Position"})
            fig.update_xaxes(side="top", tickangle=-35)
            standard_chart(fig, height=max(460, 26 * len(hm) + 160), guide="lr_heatmap")

    # ---------- TEAMS & MANUFACTURERS ----------
    left, right = st.columns(2)
    with left:
        if "team_name" in df.columns:
            st.subheader("Team Championship (calculated)")
            tp = df.groupby("team_name", as_index=False)["calc_points"].sum().sort_values("calc_points")
            standard_chart(px.bar(tp, x="calc_points", y="team_name", orientation="h", text="calc_points", color="calc_points",
                                  labels={"calc_points": "Points", "team_name": "Team"}), guide="lr_team_points")
    with right:
        con_view = views.get("constructor", pd.DataFrame())
        if {"constructor_name", "podiums"}.issubset(con_view.columns) and not con_view.empty:
            st.subheader("Podium Share by Manufacturer")
            cv = con_view.groupby("constructor_name", as_index=False)["podiums"].sum()
            standard_chart(px.pie(cv, names="constructor_name", values="podiums", hole=.5), guide="latest_constructor_podiums")

    # ---------- HEAD TO HEAD ----------
    if ev_col and "session_type" in df.columns and len(standings) >= 2:
        section_title("Battle", "⚔️ Head-to-Head", "Pick any two riders and compare them round by round.")
        names = standings["rider_name"].tolist()
        h1, h2 = st.columns(2)
        r1 = h1.selectbox("Rider A", names, index=0, key=f"{key_prefix}_h2h_a")
        r2 = h2.selectbox("Rider B", names, index=1, key=f"{key_prefix}_h2h_b")
        races = df[(df["session_type"] == "RAC") & df["rider_name"].isin([r1, r2])]
        if order_col:
            races = races.sort_values(order_col)
        if not races.empty:
            fig = px.line(races, x=ev_col, y="position", color="rider_name", markers=True,
                          labels={ev_col: "Grand Prix", "position": "Finishing position", "rider_name": "Rider"})
            fig.update_yaxes(autorange="reversed")
            sa = standings.set_index("rider_name")
            ahead = races.pivot_table(index=ev_col, columns="rider_name", values="position", aggfunc="min").dropna()
            a_wins = int((ahead[r1] < ahead[r2]).sum()) if {r1, r2}.issubset(ahead.columns) else 0
            b_wins = int((ahead[r2] < ahead[r1]).sum()) if {r1, r2}.issubset(ahead.columns) else 0
            st.markdown(stat_row_html([(f"{r1} points", fmt(sa.loc[r1, "points"])),
                                       ("Finished ahead", f"{a_wins} – {b_wins}"),
                                       (f"{r2} points", fmt(sa.loc[r2, "points"]))]), unsafe_allow_html=True)
            standard_chart(fig, height=420, guide="lr_h2h")

    # ---------- FULL CLASSIFICATION ----------
    section_title("Data", "📋 Full Classification", "Filter by Grand Prix and session; download the table as CSV.")
    f1, f2, f3 = st.columns(3)
    years = sorted(df["season_year"].dropna().astype(int).unique()) if "season_year" in df else []
    with f1:
        year = st.selectbox("Season", ["All"] + years, key=f"{key_prefix}_year")
    with f2:
        session_type = st.selectbox("Session", ["All", "RAC", "SPR"], key=f"{key_prefix}_session_type")
    with f3:
        events = sorted(df["event_name"].dropna().unique()) if "event_name" in df else []
        event = st.selectbox("Grand Prix", ["All"] + events, key=f"{key_prefix}_event")
    flt = df.copy()
    if year != "All":
        flt = flt[flt["season_year"] == year]
    if session_type != "All" and "session_type" in flt:
        flt = flt[flt["session_type"] == session_type]
    if event != "All":
        flt = flt[flt["event_name"] == event]
    if order_col:
        flt = flt.sort_values([c for c in [order_col, "session_type", "position"] if c in flt.columns], na_position="last")
    columns = ["season_year", "event_name", "country", "circuit_name", "session_type", "position", "rider_name",
               "rider_number", "team_name", "constructor_name", "calc_points", "total_laps", "gap_to_first", "status"]
    show_table(flt.rename(columns={}), columns)
    add_download_csv(flt, "motogp_latest_results_2026.csv", "Download Latest Results CSV")

    if compact:
        st.caption("Open page 11. Latest Results (2026) in the sidebar for all KPI tables.")
        return
    with st.expander("View all Latest Results KPI views"):
        for label, key in [("Rider KPI", "rider"), ("Team KPI", "team"), ("Constructor KPI", "constructor"),
                           ("Event KPI", "event"), ("Session KPI", "session")]:
            st.markdown(f"**{label}**")
            show_table(views.get(key, pd.DataFrame()))


# =========================================================
# EXTRA BIG-DATA ANALYTICS (Home + Constructor + Trend + Results pages)
# =========================================================
CHART_GUIDES.update({
    "bd_wins_leader": ("Each bar is a rider; the bar is split into Grand Prix wins (RAC) and Sprint wins (SPR). Longer bar = more victories 2020–2026.",
                       "The all-time winners' list of the dataset, and whether a rider wins mostly on Sundays or also in Sprints."),
    "bd_constructor_share": ("Each bar is one season and always adds up to 100%. The coloured blocks show each manufacturer's share of that season's points.",
                             "Shows shifts in power: a block that grows year after year means that manufacturer is getting stronger."),
    "bd_rider_heatmap": ("Rows = the 15 highest-scoring riders, columns = seasons. Each cell = points that season; brighter = more points, empty = did not race.",
                         "One picture of 7 seasons of careers: you can see when each rider peaked and who stayed consistent."),
    "bd_sunburst": ("Read from the centre outwards: inner ring = manufacturer, middle ring = team, outer ring = rider. Bigger slice = more points. Click a slice to zoom in, click the centre to go back.",
                    "Shows the full hierarchy of the championship in one chart: which riders delivered the points for which team and bike."),
    "bd_efficiency": ("Each bar is a manufacturer. Bar length = average points scored per race start (total points ÷ number of starts).",
                      "A fairer comparison than total points, because brands with more bikes on the grid naturally collect more points."),
    "bd_unique_winners": ("Bars = number of different riders who won at least one race that season; the line = total races + sprints held.",
                          "A competitiveness index: more different winners means a more open, less predictable championship."),
    "bd_calendar": ("Rows = seasons, columns = months. Each cell = number of result records in that month; empty = no racing.",
                    "Shows the shape of the MotoGP calendar (season start, summer break, finale) and how much data each month produced."),
    "bd_points_session": ("For each season, the stacked bar shows points from Grand Prix races (RAC) and from Sprints (SPR).",
                          "Shows how the Sprint format (from 2023) changed how points are earned."),
    "bd_podium_share": ("Each slice is a manufacturer. Bigger slice = bigger share of all podium finishes (top 3) 2020–2026.",
                        "Who reaches the podium most often across all seasons."),
    "bd_dnf": ("The line shows the % of entries per season that scored zero points (finished outside the points or did not finish).",
               "A simple reliability/competitiveness indicator: a higher % means more crashes, retirements or a deeper field."),
    "con_wins_season": ("Each bar is a season, split by manufacturer. Bar height = number of wins.",
                        "Shows which manufacturer won the most races in each season."),
    "con_avg_finish": ("Each box is one manufacturer: the middle line is the typical finishing position, the box holds the middle 50% of results. Lower = better.",
                       "Compares not only the best result but the typical result of every bike brand."),
    "trend_avg_points": ("The line shows average points per entry in each season.",
                         "Normalises the season totals: tells us if scoring per rider changed, independent of calendar size."),
    "trend_events": ("Bars = number of different events (Grand Prix weekends) recorded per season.",
                     "Explains the size of each season, which drives total points and records."),
    "results_podium_bar": ("Each bar is a rider in the filtered results. Longer bar = more points in the current filter.",
                           "Top scorers for exactly the season/session/event you selected."),
})


def season_champions_table(df):
    if not {"season_year", "rider_name", "points"}.issubset(df.columns):
        return pd.DataFrame()
    agg = df.groupby(["season_year", "rider_name"], as_index=False)["points"].sum()
    champs = agg.sort_values("points", ascending=False).drop_duplicates("season_year").sort_values("season_year")
    if "team_name" in df.columns:
        last_team = (df.sort_values("session_date") if "session_date" in df.columns else df) \
            .groupby(["season_year", "rider_name"])["team_name"].last().rename("team_name").reset_index()
        champs = champs.merge(last_team, on=["season_year", "rider_name"], how="left")
    return champs


def render_hall_of_fame(df):
    """All-time Top 3 riders 2020–2026 as a podium, plus record holders."""
    if not {"rider_name", "points", "position"}.issubset(df.columns) or df.empty:
        return
    d = df.copy()
    d["points"] = pd.to_numeric(d["points"], errors="coerce").fillna(0)
    agg = d.groupby("rider_name", as_index=False).agg(points=("points", "sum"),
                                                      wins=("position", lambda x: int((x == 1).sum())),
                                                      podiums=("position", lambda x: int((x <= 3).sum())),
                                                      starts=("position", "size"))
    agg = agg.sort_values("points", ascending=False).reset_index(drop=True)
    last = (d.sort_values("session_date") if "session_date" in d.columns else d).groupby("rider_name").last()
    rows = []
    for i, r in agg.head(3).iterrows():
        rows.append({"position": i + 1, "rider_name": r["rider_name"],
                     "team_name": f"{fmt(r['points'])} pts · {fmt(r['wins'])} wins · {fmt(r['podiums'])} podiums",
                     "constructor_name": last.loc[r["rider_name"]].get("constructor_name") if r["rider_name"] in last.index else None})
    section_title("Hall of Fame 2020–2026", "👑 All-Time Top 3 Riders",
                  "The three riders with the most championship points across all seven seasons in the dataset.")
    left, right = st.columns([3, 2])
    with left:
        st.markdown(podium_steps_html(rows), unsafe_allow_html=True)
    with right:
        records = []
        if not agg.empty:
            w = agg.sort_values("wins", ascending=False).iloc[0]
            p = agg.sort_values("podiums", ascending=False).iloc[0]
            s_ = agg.sort_values("starts", ascending=False).iloc[0]
            records = [("🥇 Most wins", w["rider_name"], f"{fmt(w['wins'])} wins"),
                       ("🏆 Most podiums", p["rider_name"], f"{fmt(p['podiums'])} podiums"),
                       ("🏁 Most starts", s_["rider_name"], f"{fmt(s_['starts'])} races + sprints")]
        if "season_year" in d.columns:
            best = d.groupby(["season_year", "rider_name"])["points"].sum().sort_values(ascending=False)
            if len(best):
                (yr, nm), pts = best.index[0], best.iloc[0]
                records.append(("⭐ Best single season", nm, f"{fmt(pts)} pts in {int(yr)}"))
        st.markdown('<div class="lr-card"><div class="lr-card-k">📜 RECORD BOOK</div>' + "".join(
            f"<div style='margin-top:6px'><span class='lr-muted'>{html.escape(k)}</span><br><b>{html.escape(str(n))}</b> "
            f"<span class='lr-muted'>· {html.escape(v)}</span></div>" for k, n, v in records) + "</div>",
            unsafe_allow_html=True)


def render_home_bigdata(df):
    """Additional Home charts: each answers one clear question about 2020–2026."""
    need = {"season_year", "rider_name", "position", "points"}
    if not need.issubset(df.columns) or df.empty:
        return
    d = df.copy()
    d["season_year"] = d["season_year"].astype(int)
    d["points"] = pd.to_numeric(d["points"], errors="coerce").fillna(0)

    st.divider()
    st.subheader("🏆 Season Leaders 2020–2026")
    st.caption("The rider with the most points in each season of the dataset (Race + Sprint points).")
    champs = season_champions_table(d)
    if not champs.empty:
        cols = st.columns(min(len(champs), 7))
        for col, (_, row) in zip(cols * 2, champs.iterrows()):
            with col:
                with st.container(border=True):
                    show_rider_photo(row["rider_name"], height=130)
                    st.markdown(f"**{int(row['season_year'])}**  \n{row['rider_name']}")
                    st.caption(f"{fmt(row['points'])} pts" + (f" · {row['team_name']}" if pd.notna(row.get("team_name")) else ""))

    st.divider()
    st.subheader("🥇 Who wins the most?")
    left, right = st.columns(2)
    with left:
        st.markdown("**Most Wins — Race & Sprint**")
        wins = d[d["position"] == 1]
        if not wins.empty and "session_type" in d.columns:
            w = wins.groupby(["rider_name", "session_type"], as_index=False).size().rename(columns={"size": "wins"})
            order = w.groupby("rider_name")["wins"].sum().sort_values(ascending=False).head(12).index
            w = w[w["rider_name"].isin(order)]
            fig = px.bar(w, x="wins", y="rider_name", color="session_type", orientation="h",
                         category_orders={"rider_name": list(order)},
                         labels={"wins": "Wins", "rider_name": "Rider", "session_type": "Session"})
            top = w.groupby("rider_name")["wins"].sum()
            standard_chart(fig, height=460, guide="bd_wins_leader",
                           insight=insight_text(lambda: f"{top.idxmax()} has the most wins: {int(top.max())}."))
    with right:
        st.markdown("**Podium Share by Manufacturer**")
        if "constructor_name" in d.columns:
            pod = d[d["position"] <= 3].groupby("constructor_name", as_index=False).size().rename(columns={"size": "podiums"})
            if not pod.empty:
                standard_chart(px.pie(pod, names="constructor_name", values="podiums", hole=.5), height=460,
                               guide="bd_podium_share",
                               insight=insight_text(lambda: f"{pod.loc[pod['podiums'].idxmax(), 'constructor_name']} has "
                                                            f"{pod['podiums'].max() / pod['podiums'].sum() * 100:.0f}% of all podiums."))

    st.subheader("🔥 Rider Points Heatmap — Top 15 Riders × Season")
    top15 = d.groupby("rider_name")["points"].sum().nlargest(15).index
    hm = d[d["rider_name"].isin(top15)].pivot_table(index="rider_name", columns="season_year", values="points", aggfunc="sum")
    hm = hm.loc[hm.sum(axis=1).sort_values(ascending=False).index]
    if not hm.empty:
        fig = px.imshow(hm, text_auto=".0f", aspect="auto", color_continuous_scale=[[0, "#1a1c26"], [.5, "#e32645"], [1, "#ffd23f"]],
                        labels={"x": "Season", "y": "Rider", "color": "Points"})
        standard_chart(fig, height=560, guide="bd_rider_heatmap")

    if "constructor_name" in d.columns:
        st.subheader("🏭 Manufacturer Battle")
        left, right = st.columns(2)
        with left:
            st.markdown("**Points Share by Manufacturer per Season (%)**")
            cs = d.groupby(["season_year", "constructor_name"], as_index=False)["points"].sum()
            cs["share"] = cs["points"] / cs.groupby("season_year")["points"].transform("sum") * 100
            standard_chart(px.bar(cs, x="season_year", y="share", color="constructor_name",
                                  labels={"season_year": "Season", "share": "Share of points (%)", "constructor_name": "Manufacturer"}),
                           height=440, guide="bd_constructor_share")
        with right:
            st.markdown("**Points per Start — Manufacturer Efficiency**")
            eff = d.groupby("constructor_name", as_index=False).agg(points=("points", "sum"), starts=("position", "count"))
            eff["points_per_start"] = (eff["points"] / eff["starts"]).round(2)
            eff = eff.sort_values("points_per_start")
            standard_chart(px.bar(eff, x="points_per_start", y="constructor_name", orientation="h", text="points_per_start",
                                  color="points_per_start", labels={"points_per_start": "Points per start", "constructor_name": "Manufacturer"}),
                           height=440, guide="bd_efficiency",
                           insight=insight_text(lambda: f"Most efficient: {eff.iloc[-1]['constructor_name']} with "
                                                        f"{eff.iloc[-1]['points_per_start']:.2f} points per start."))

    if {"constructor_name", "team_name"}.issubset(d.columns):
        st.subheader("🌐 Championship Hierarchy — Manufacturer → Team → Rider")
        sb = d.groupby(["constructor_name", "team_name", "rider_name"], as_index=False)["points"].sum()
        sb = sb[sb["points"] > 0]
        if not sb.empty:
            sun = px.sunburst(sb, path=["constructor_name", "team_name", "rider_name"], values="points",
                              color="constructor_name")
            sun.update_traces(hovertemplate="<b>%{label}</b><br>Points: %{value:,.0f}<extra></extra>")
            standard_chart(sun, height=620, guide="bd_sunburst")

    st.subheader("⚔️ How competitive is each season?")
    left, right = st.columns(2)
    with left:
        st.markdown("**Different Winners vs Number of Races**")
        comp = d.groupby("season_year").apply(
            lambda g: pd.Series({"different_winners": g.loc[g["position"] == 1, "rider_name"].nunique(),
                                 "races": int((g["position"] == 1).sum())}), include_groups=False).reset_index()
        fig = go.Figure()
        fig.add_bar(x=comp["season_year"], y=comp["different_winners"], name="Different winners")
        fig.add_scatter(x=comp["season_year"], y=comp["races"], name="Races + sprints", mode="lines+markers", yaxis="y2")
        fig.update_layout(yaxis=dict(title="Different winners"), yaxis2=dict(title="Races + sprints", overlaying="y", side="right"),
                          xaxis=dict(title="Season"))
        standard_chart(fig, height=420, guide="bd_unique_winners",
                       insight=insight_text(lambda: f"Most open season: {int(comp.loc[comp['different_winners'].idxmax(), 'season_year'])} "
                                                    f"with {int(comp['different_winners'].max())} different winners."))
    with right:
        st.markdown("**Zero-Point Entries per Season (%)**")
        zero = d.groupby("season_year", as_index=False).agg(zero_pct=("points", lambda x: (x == 0).mean() * 100))
        standard_chart(px.line(zero, x="season_year", y="zero_pct", markers=True,
                               labels={"season_year": "Season", "zero_pct": "Entries with 0 points (%)"}),
                       height=420, guide="bd_dnf")

    left, right = st.columns(2)
    with left:
        if "session_type" in d.columns:
            st.markdown("**Points from Races vs Sprints**")
            ps = d.groupby(["season_year", "session_type"], as_index=False)["points"].sum()
            standard_chart(px.bar(ps, x="season_year", y="points", color="session_type",
                                  labels={"season_year": "Season", "points": "Points", "session_type": "Session"}),
                           height=420, guide="bd_points_session")
    with right:
        if "session_date" in d.columns and d["session_date"].notna().any():
            st.markdown("**Racing Calendar — Records per Month**")
            cal = d.dropna(subset=["session_date"]).copy()
            cal["month"] = cal["session_date"].dt.month
            grid = cal.pivot_table(index="season_year", columns="month", values="position", aggfunc="count")
            grid = grid.reindex(columns=range(1, 13))
            grid.columns = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
            standard_chart(px.imshow(grid, text_auto=True, aspect="auto",
                                     color_continuous_scale=[[0, "#1a1c26"], [1, "#e32645"]],
                                     labels={"x": "Month", "y": "Season", "color": "Records"}),
                           height=420, guide="bd_calendar")


def kpi_tiles(items, columns=None):
    """Eye-catching KPI cards: items = [(icon, label, value, sub-text), ...]."""
    n = columns or min(len(items), 6)
    st.markdown(
        f'<div class="lr-tiles" style="grid-template-columns:repeat({n},minmax(0,1fr))">' + "".join(
            f'<div class="lr-tile"><div class="lr-tile-i">{i}</div><div class="lr-tile-k">{html.escape(str(k))}</div>'
            f'<div class="lr-tile-v" title="{html.escape(str(v))}">{html.escape(str(v))}</div>'
            f'<div class="lr-tile-s">{html.escape(str(sub))}</div></div>' for i, k, v, sub in items) + "</div>",
        unsafe_allow_html=True)


def stat_row_html(items):
    """Compact stat boxes that never truncate long numbers (unlike narrow st.metric)."""
    return ('<div class="team-kpi-grid">' + "".join(
        f'<div class="team-kpi-card"><div class="team-kpi-label">{html.escape(label)}</div>'
        f'<div class="team-kpi-value">{html.escape(str(value))}</div></div>' for label, value in items) + "</div>")


def render_constructor_extra(df):
    if not {"constructor_name", "position", "season_year"}.issubset(df.columns) or df.empty:
        return
    d = df.copy()
    st.subheader("🏭 Manufacturer Profiles")
    prof = d.groupby("constructor_name", as_index=False).agg(
        points=("points", "sum"), wins=("position", lambda x: int((x == 1).sum())),
        podiums=("position", lambda x: int((x <= 3).sum())), starts=("position", "count"),
        riders=("rider_name", "nunique")).sort_values("points", ascending=False)
    for start in range(0, len(prof), 3):
        cols = st.columns(3)
        for col, (_, row) in zip(cols, prof.iloc[start:start + 3].iterrows()):
            with col:
                with st.container(border=True):
                    show_team_logo(row["constructor_name"], row["constructor_name"], width=110)
                    st.markdown(f"**{row['constructor_name']}**")
                    st.markdown(stat_row_html([("Points", fmt(row["points"])), ("Wins", fmt(row["wins"])),
                                               ("Podiums", fmt(row["podiums"]))]), unsafe_allow_html=True)
                    st.caption(f"{fmt(row['starts'])} starts · {fmt(row['riders'])} riders · "
                               f"win rate {row['wins'] / max(row['starts'], 1) * 100:.1f}%")
    left, right = st.columns(2)
    with left:
        st.subheader("Wins per Season by Manufacturer")
        w = d[d["position"] == 1].groupby(["season_year", "constructor_name"], as_index=False).size().rename(columns={"size": "wins"})
        if not w.empty:
            standard_chart(px.bar(w, x="season_year", y="wins", color="constructor_name",
                                  labels={"season_year": "Season", "wins": "Wins", "constructor_name": "Manufacturer"}),
                           guide="con_wins_season")
    with right:
        st.subheader("Typical Finishing Position by Manufacturer")
        standard_chart(px.box(d, x="constructor_name", y="position", color="constructor_name",
                              labels={"constructor_name": "Manufacturer", "position": "Finishing position"})
                       .update_yaxes(autorange="reversed").update_layout(showlegend=False),
                       guide="con_avg_finish")


def render_trend_extra(df):
    if not {"season_year", "points"}.issubset(df.columns) or df.empty:
        return
    d = df.copy()
    left, right = st.columns(2)
    with left:
        st.subheader("Average Points per Entry")
        ap = d.groupby("season_year", as_index=False)["points"].mean().rename(columns={"points": "avg_points"})
        standard_chart(px.line(ap, x="season_year", y="avg_points", markers=True,
                               labels={"season_year": "Season", "avg_points": "Average points per entry"}),
                       guide="trend_avg_points")
    with right:
        st.subheader("Events per Season")
        key = "event_id" if "event_id" in d.columns else ("event_name" if "event_name" in d.columns else None)
        if key:
            ev = d.groupby("season_year", as_index=False)[key].nunique().rename(columns={key: "events"})
            standard_chart(px.bar(ev, x="season_year", y="events", text="events",
                                  labels={"season_year": "Season", "events": "Events (Grand Prix weekends)"}),
                           guide="trend_events")


def render_results_extra(data):
    if data.empty or not {"rider_name", "position"}.issubset(data.columns):
        return
    if "event_name" in data.columns and data["event_name"].nunique() == 1:
        for session in [s for s in ["RAC", "SPR"] if "session_type" in data.columns and (data["session_type"] == s).any()]:
            pod = data[(data["session_type"] == session) & data["position"].between(1, 3)].sort_values("position")
            if pod.empty:
                continue
            st.subheader(f"🏆 Podium — {'Grand Prix' if session == 'RAC' else 'Sprint'}")
            cols = st.columns(3)
            for col, (_, row) in zip(cols, pod.head(3).iterrows()):
                with col:
                    with st.container(border=True):
                        show_rider_photo(row["rider_name"], height=170)
                        st.markdown(f"**P{int(row['position'])} · {row['rider_name']}**")
                        st.caption(" · ".join(str(row.get(c)) for c in ["team_name", "constructor_name"]
                                              if c in data.columns and pd.notna(row.get(c))))
    if "points" in data.columns:
        top = data.groupby("rider_name", as_index=False)["points"].sum().nlargest(15, "points").sort_values("points")
        if top["points"].sum() > 0:
            st.subheader("Top Scorers in this Selection")
            standard_chart(px.bar(top, x="points", y="rider_name", orientation="h", text="points", color="points",
                                  labels={"points": "Points", "rider_name": "Rider"}),
                           height=max(380, 26 * len(top) + 120), guide="results_podium_bar")


# =========================================================
# 01 HOME DASHBOARD
# =========================================================
if page == "01. Home Dashboard":
    motogp_logo = ASSETS_DIR / "motogp_logo.png"
    page_header("Championship Overview",
                "Seven seasons of MotoGP results in one place — standings, rising riders, constructor strength and the latest timing snapshot.",
                "Race & Performance", ["2020–2026", f"{len(raw_df):,} race records"], logo=motogp_logo)
    page_intro('What happened in MotoGP from 2020 to 2026, and what is happening right now?',
               "The top strip shows Malaysia time, the live timing snapshot and the latest 2026 podium. Tab 1 = Live Timing race control, Tab 2 = latest 2026 results, Tab 3 = seven-season overview. Hover any chart for exact values; every chart has a short 'How to read' note under it.")
    total_riders = raw_df["rider_name"].nunique() if "rider_name" in raw_df else 0
    total_events = raw_df["event_id"].nunique() if "event_id" in raw_df else 0
    total_points = metric_or_zero(valid_df, "points")
    total_podiums = int((valid_df["position"] <= 3).sum()) if "position" in valid_df else 0
    total_seasons = int(valid_df["season_year"].nunique()) if "season_year" in valid_df else 0

    kpi_tiles([("🗄️", "Race records", fmt(len(raw_df)), "rows in the data warehouse"),
               ("🏍️", "Riders", fmt(total_riders), "different riders 2020–2026"),
               ("🏁", "Events", fmt(total_events), "Grand Prix weekends"),
               ("📅", "Seasons", fmt(total_seasons), "2020 → 2026"),
               ("⭐", "Championship points", fmt(total_points), "awarded in total"),
               ("🏆", "Podium finishes", fmt(total_podiums), "top-3 results")])

    with st.expander("🛠️ How this project works — from raw race data to predictions", expanded=False):
        pipeline = [
            ("1 · Collect", "Race results 2020–2026, 2026 latest results and live timing are collected from the MotoGP data services with Python scripts."),
            ("2 · Clean & transform (ETL)", "Names, positions, points, dates and sessions are cleaned and standardised into one consistent table."),
            ("3 · Store (Big Data)", "The data is loaded into an Apache Hive data warehouse (motogp_dw) with analytical views per rider, team, constructor and circuit."),
            ("4 · Analyse", "This dashboard turns the Hive views into interactive charts — 2D, 3D and animated."),
            ("5 · Predict (ML)", "A Decision Tree, chosen from four algorithms, estimates each rider's chance of a Top-10 finish."),
            ("6 · Present", "Everything is deployed as this Streamlit web app (Hive locally, CSV copy on Streamlit Cloud)."),
        ]
        st.markdown('<div class="mg-steps">' + "".join(
            f'<div class="mg-step"><b>{html.escape(t)}</b><span>{html.escape(d)}</span></div>' for t, d in pipeline)
            + '</div>', unsafe_allow_html=True)

    # Live wall clock: Malaysia Time (UTC+8). This clock is independent of
    # the stored race snapshot and does not imply that timing data is streaming.
    # Top strip: Malaysia clock + live snapshot headline + latest 2026 podium,
    # always visible on Home before the tabs.
    strip_clock, strip_live, strip_latest = st.columns([1, 1.2, 1.2])
    with strip_clock:
        embed_html(
            """
            <style>html,body{margin:0;padding:0;background:transparent;}</style>
            <div style="font-family:Arial,sans-serif;background:linear-gradient(110deg,#191b25,#251820);
                        border:1px solid rgba(227,38,69,.45);border-radius:14px;padding:13px 18px;color:#fff;
                        box-sizing:border-box;height:103px;margin:0;">
              <div style="font-size:11px;letter-spacing:1.5px;color:#ff8798;font-weight:800;">
                🕒 MALAYSIA TIME · MYT (UTC+8)
              </div>
              <div id="motogp-myt-clock" style="font-size:30px;font-weight:900;letter-spacing:1px;
                        font-variant-numeric:tabular-nums;margin-top:3px;">--:--:--</div>
              <div id="motogp-myt-date" style="font-size:13px;color:#c7c9d3;margin-top:2px;">Loading date…</div>
            </div>
            <script>
              const timeNode = document.getElementById("motogp-myt-clock");
              const dateNode = document.getElementById("motogp-myt-date");
              function updateMalaysiaClock() {
                const now = new Date();
                const options = { timeZone: "Asia/Kuala_Lumpur", hour: "2-digit",
                  minute: "2-digit", second: "2-digit", hour12: false };
                timeNode.textContent = new Intl.DateTimeFormat("en-GB", options).format(now);
                dateNode.textContent = new Intl.DateTimeFormat("en-GB", {
                  timeZone: "Asia/Kuala_Lumpur", weekday: "long", day: "2-digit",
                  month: "long", year: "numeric"
                }).format(now);
              }
              updateMalaysiaClock();
              setInterval(updateMalaysiaClock, 1000);
            </script>
            """,
            height=105
        )
    with strip_live:
        try:
            _live_head, _live_src = load_live_timing()
            _live_head = normalize_live_columns(_live_head) if not _live_head.empty else _live_head
        except Exception:
            _live_head, _live_src = pd.DataFrame(), "none"
        if _live_head is not None and not _live_head.empty:
            _r = _live_head.iloc[0]
            _ev = html.escape(str(_r.get("event_name", "MotoGP Event")))
            _se = html.escape(str(_r.get("session_name", "")))
            _stt = html.escape(str(_r.get("session_status", "")))
            _live_html = (f'<div class="mg-strip"><div class="mg-strip-k">📡 LIVE TIMING SNAPSHOT</div>'
                          f'<div class="mg-strip-v">{_ev}</div><div class="mg-strip-s">Session {_se} · status {_stt} · '
                          f'full board in the Live Timing tab below</div></div>')
        else:
            _live_html = ('<div class="mg-strip"><div class="mg-strip-k">📡 LIVE TIMING SNAPSHOT</div>'
                          '<div class="mg-strip-v">No snapshot found</div><div class="mg-strip-s">Open the Live Timing tab '
                          'below for the data check</div></div>')
        st.markdown(_live_html, unsafe_allow_html=True)
    with strip_latest:
        try:
            _lat = get_latest_data()["valid"]
            _pod = _lat.copy()
            if "session_date" in _pod and _pod["session_date"].notna().any():
                _pod = _pod[_pod["session_date"] == _pod["session_date"].max()]
            if "session_type" in _pod and (_pod["session_type"] == "RAC").any():
                _pod = _pod[_pod["session_type"] == "RAC"]
            _pod = _pod[pd.to_numeric(_pod["position"], errors="coerce").between(1, 3)].sort_values("position")
            _names = " · ".join(f"P{int(p)} {html.escape(str(n))}" for p, n in zip(_pod["position"], _pod["rider_name"]))
            _evn = html.escape(str(_pod.iloc[0].get("event_name", "Latest Grand Prix")))
            _lat_html = (f'<div class="mg-strip"><div class="mg-strip-k">🏆 LATEST RESULT 2026</div>'
                         f'<div class="mg-strip-v">{_evn}</div><div class="mg-strip-s">{_names}</div></div>')
        except Exception:
            _lat_html = ('<div class="mg-strip"><div class="mg-strip-k">🏆 LATEST RESULT 2026</div>'
                         '<div class="mg-strip-v">Not available</div><div class="mg-strip-s">See the Latest Results tab below</div></div>')
        st.markdown(_lat_html, unsafe_allow_html=True)

    # Live Timing is the FIRST tab, so it is the first thing visible on Home.
    tab_live, tab_latest, tab_overview = st.tabs(
        ["📡  Live Timing · Race Control", "🏆  Latest Results (2026)", "📊  Season Overview 2020–2026"])
    with tab_overview:
        try:
            render_hall_of_fame(valid_df)
        except Exception as error:
            friendly_error("Hall of Fame could not be drawn", "The all-time podium hit an unexpected data format.", error=error)
        section_title("Season by season", "📊 Championship Overview")
        if "season_year" in season_df and "total_points" in season_df:
            left, right = st.columns(2)
            with left:
                st.subheader("Championship Points by Season")
                d = season_df.sort_values("season_year")
                standard_chart(px.bar(d, x="season_year", y="total_points", text="total_points",
                                      labels={"season_year": "Season", "total_points": "Points"}), guide="home_points_season", insight=insight_text(lambda: f"Highest-scoring season: {int(d.loc[d['total_points'].idxmax(), 'season_year'])} with {fmt(d['total_points'].max())} points."))
            with right:
                st.subheader("Race vs Sprint Distribution")
                if {"session_type", "total_entries"}.issubset(session_df.columns):
                    standard_chart(px.pie(session_df, names="session_type", values="total_entries", hole=.55), guide="home_race_sprint")
        st.subheader("Rider Performance — Bubble Chart")
        if {"rider_name", "total_points", "total_entries", "podium_finishes"}.issubset(rider_df.columns):
            bubbles = rider_df.groupby("rider_name", as_index=False).agg(
                total_points=("total_points", "sum"),
                total_entries=("total_entries", "sum"),
                podium_finishes=("podium_finishes", "sum")
            )
        elif {"rider_name", "points", "position"}.issubset(valid_df.columns):
            bubbles = valid_df.groupby("rider_name", as_index=False).agg(
                total_points=("points", "sum"),
                total_entries=("position", "count"),
                podium_finishes=("position", lambda x: (x <= 3).sum())
            )
        else:
            bubbles = pd.DataFrame()
        if not bubbles.empty:
            standard_chart(px.scatter(
                bubbles, x="total_entries", y="total_points", size="podium_finishes",
                color="podium_finishes", hover_name="rider_name", size_max=42,
                labels={"total_entries": "Entries", "total_points": "Points",
                        "podium_finishes": "Podiums"}
            ), guide="home_rider_bubble")
        else:
            st.info("Rider bubble chart requires rider, points and finishing-position columns.")
        # Featured rider cards with local rider portraits (when available)
        st.divider()
        st.subheader("🏍️ Featured Riders — Championship Leaders")
        if {"rider_name", "total_points"}.issubset(rider_df.columns):
            home_top = rider_df.groupby("rider_name", as_index=False).agg(
                total_points=("total_points", "sum"),
                total_entries=("total_entries", "sum") if "total_entries" in rider_df.columns else ("total_points", "count"),
                podium_finishes=("podium_finishes", "sum") if "podium_finishes" in rider_df.columns else ("total_points", "count")
            ).sort_values("total_points", ascending=False).head(10)
            card_cols = st.columns(3)
            for idx, (_, rider_row) in enumerate(home_top.head(6).iterrows()):
                with card_cols[idx % 3]:
                    with st.container(border=True):
                        show_rider_photo(rider_row["rider_name"], height=200)
                        st.markdown(f"**{idx + 1}. {rider_row['rider_name']}**")
                        m1, m2 = st.columns(2)
                        m1.metric("Points", fmt(rider_row["total_points"]))
                        m2.metric("Podiums", fmt(rider_row["podium_finishes"]))

            st.subheader("Top 10 Riders — Championship Points")
            standard_chart(px.bar(
                home_top.sort_values("total_points"), x="total_points", y="rider_name",
                orientation="h", text="total_points", color="podium_finishes",
                hover_data=["total_entries"], labels={"total_points": "Championship Points", "rider_name": "Rider", "podium_finishes": "Podiums"}
            ), guide="home_top10", insight=insight_text(lambda: f"{home_top.iloc[0]['rider_name']} leads the dataset with {fmt(home_top.iloc[0]['total_points'])} points and {fmt(home_top.iloc[0]['podium_finishes'])} podiums."))

        # Additional dashboard visualisations
        chart_left, chart_right = st.columns(2)
        with chart_left:
            st.subheader("🏆 Constructor Championship")
            if {"constructor_name", "total_points"}.issubset(constructor_df.columns):
                constructor_chart = constructor_df.groupby("constructor_name", as_index=False)["total_points"].sum().sort_values("total_points", ascending=False)
                standard_chart(px.bar(constructor_chart, x="constructor_name", y="total_points", color="total_points", text="total_points"), guide="home_constructor", insight=insight_text(lambda: f"{constructor_chart.iloc[0]['constructor_name']} has {constructor_chart.iloc[0]['total_points'] / constructor_chart['total_points'].sum() * 100:.0f}% of all constructor points."))
            else:
                st.info("Constructor KPI data is unavailable.")
        with chart_right:
            st.subheader("🏁 Circuit Entries")
            if {"circuit_name", "total_entries"}.issubset(circuit_df.columns):
                circuit_chart = circuit_df.groupby("circuit_name", as_index=False)["total_entries"].sum().nlargest(10, "total_entries").sort_values("total_entries")
                standard_chart(px.bar(circuit_chart, x="total_entries", y="circuit_name", orientation="h", color="total_entries"), guide="home_circuit_entries")
            else:
                st.info("Circuit KPI data is unavailable.")

        # Extra demo-friendly charts built directly from available race rows
        st.divider()
        st.subheader("📈 Championship Insights & Race Statistics")
        insight_left, insight_right = st.columns(2)
        with insight_left:
            st.markdown("**Finishing Position Distribution**")
            if "position" in valid_df.columns:
                finish_positions = valid_df[valid_df["position"].between(1, 20)].copy()
                if not finish_positions.empty:
                    pos_counts = finish_positions.groupby("position", as_index=False).size().rename(columns={"size": "finishes"})
                    standard_chart(px.bar(pos_counts, x="position", y="finishes",
                                         labels={"position": "Finishing Position", "finishes": "Number of Results"},
                                         color="finishes", text="finishes"), guide="home_finish_dist")
                else:
                    st.info("No classified finishing-position data available.")
            else:
                st.info("Finishing-position column is not available in this dataset.")
        with insight_right:
            st.markdown("**Race & Sprint Entries by Season**")
            if {"season_year", "session_type"}.issubset(valid_df.columns):
                session_trend = valid_df.groupby(["season_year", "session_type"], as_index=False).size().rename(columns={"size": "entries"})
                standard_chart(px.bar(session_trend, x="season_year", y="entries", color="session_type", barmode="group",
                                     labels={"season_year": "Season", "entries": "Rider Entries", "session_type": "Session"}), guide="home_entries_season")
            else:
                st.info("Season or session-type data is not available.")

        insight_left2, insight_right2 = st.columns(2)
        with insight_left2:
            st.markdown("**Podium Finishes by Season**")
            if {"season_year", "position"}.issubset(valid_df.columns):
                podium_trend = valid_df[valid_df["position"] <= 3].groupby("season_year", as_index=False).size().rename(columns={"size": "podiums"})
                if not podium_trend.empty:
                    standard_chart(px.line(podium_trend.sort_values("season_year"), x="season_year", y="podiums", markers=True,
                                          labels={"season_year": "Season", "podiums": "Podium Finishes"}), guide="home_podium_trend")
                else:
                    st.info("No podium records found.")
            else:
                st.info("Position/season fields are unavailable.")
        with insight_right2:
            st.markdown("**Points vs Average Finishing Position — Top Riders**")
            if {"rider_name", "points", "position"}.issubset(valid_df.columns):
                rider_scatter = valid_df.groupby("rider_name", as_index=False).agg(points_total=("points", "sum"), avg_position=("position", "mean"), starts=("position", "count"))
                rider_scatter = rider_scatter[rider_scatter["starts"] >= 3].nlargest(25, "points_total")
                if not rider_scatter.empty:
                    standard_chart(px.scatter(rider_scatter, x="avg_position", y="points_total", size="starts", color="points_total",
                                             hover_name="rider_name", labels={"avg_position": "Average Finish (lower is better)", "points_total": "Total Points", "starts": "Starts"}), guide="home_points_vs_pos")
                else:
                    st.info("Not enough rider result history for this chart.")
            else:
                st.info("Rider, points or position fields are unavailable.")

        # Big Data project: dataset coverage, session composition and data quality
        st.divider()
        st.subheader("🗄️ Big Data Dataset Intelligence")
        st.caption("Dataset scale, season coverage, session mix and data completeness — calculated from the loaded results dataset.")
        big_left, big_right = st.columns(2)
        with big_left:
            st.markdown("**Dataset Records by Season**")
            if "season_year" in raw_df.columns:
                coverage = raw_df.dropna(subset=["season_year"]).groupby("season_year", as_index=False).size().rename(columns={"size": "records"}).sort_values("season_year")
                if not coverage.empty:
                    standard_chart(px.area(coverage, x="season_year", y="records", markers=True, labels={"season_year": "Season", "records": "Dataset Records"}), guide="home_records_season")
                else:
                    st.info("Season coverage is unavailable.")
            else:
                st.info("Season-year column is unavailable.")
        with big_right:
            st.markdown("**Session Composition by Season**")
            if {"season_year", "session_type"}.issubset(raw_df.columns):
                composition = raw_df.groupby(["season_year", "session_type"], as_index=False).size().rename(columns={"size": "records"})
                if not composition.empty:
                    standard_chart(px.bar(composition, x="season_year", y="records", color="session_type", barmode="stack", labels={"season_year": "Season", "records": "Records", "session_type": "Session Type"}), guide="home_session_comp")
            else:
                st.info("Season or session type fields are unavailable.")

        quality_left, quality_right = st.columns(2)
        with quality_left:
            st.markdown("**Top Circuits by Dataset Records**")
            if "circuit_name" in raw_df.columns:
                circuit_volume = raw_df[raw_df["circuit_name"].notna()].groupby("circuit_name", as_index=False).size().rename(columns={"size": "records"}).nlargest(10, "records").sort_values("records")
                if not circuit_volume.empty:
                    standard_chart(px.bar(circuit_volume, x="records", y="circuit_name", orientation="h", color="records", labels={"records": "Records", "circuit_name": "Circuit"}), guide="home_top_circuits")
                else:
                    st.info("Circuit records are unavailable.")
            else:
                st.info("Circuit-name column is unavailable.")
        with quality_right:
            st.markdown("**Data Completeness by Key Field**")
            key_fields = [c for c in ["season_year", "event_id", "session_type", "rider_name", "position", "points", "circuit_name"] if c in raw_df.columns]
            if key_fields and len(raw_df):
                completeness = pd.DataFrame({"field": key_fields, "complete_pct": [round(raw_df[c].notna().mean() * 100, 2) for c in key_fields]})
                standard_chart(px.bar(completeness.sort_values("complete_pct"), x="complete_pct", y="field", orientation="h", range_x=[0, 100], text="complete_pct", labels={"complete_pct": "Non-missing values (%)", "field": "Data Field"}), guide="home_completeness", insight=insight_text(lambda: f"Average completeness across key fields: {completeness['complete_pct'].mean():.1f}%."))
            else:
                st.info("No key fields are available for completeness analysis.")

        try:
            render_home_bigdata(valid_df)
        except Exception as error:
            friendly_error("Some extra charts could not be drawn",
                           "One of the additional Big Data charts hit an unexpected data format and was skipped.",
                           "The rest of the Home page is unaffected.", error=error)
        with st.expander("🖼️ Image & asset check (for the developer)"):
            try:
                asset_check_panel(valid_df)
            except Exception as error:
                st.caption(f"Asset check unavailable: {error}")

    with tab_live:
        # =========================================================
        # LIVE TIMING — HOME DASHBOARD SECTION
        # =========================================================

        st.header("🏁 MotoGP Live Timing — Race Control Centre")
        st.caption(
            ("Latest timing snapshot from committed CSV • Rider leaderboard • Session intelligence"
             if IS_CLOUD else
             "Latest timing snapshot stored in Apache Hive • Rider leaderboard • Session intelligence")
        )


        def _render_live_board():
            try:
                top_left, top_right = st.columns([4, 1])
                with top_right:
                    if st.button("↻ Refresh Snapshot", type="primary", key="reload_live_timing", **STRETCH):
                        load_live_timing.clear()
                        st.rerun()

                try:
                    with st.spinner("Retrieving latest timing snapshot..."):
                        live_df, live_source = load_live_timing()
                        live_df = normalize_live_columns(live_df) if live_df is not None and not live_df.empty else live_df
                except Exception as error:
                    friendly_error("Live Timing data could not be read",
                                   "The timing snapshot exists but could not be opened.",
                                   "Press ↻ Refresh Snapshot, or re-run the live-timing collector.", error=error)
                    live_df, live_source = pd.DataFrame(), "none"

                if live_df is None or live_df.empty:
                    friendly_error(
                        "No timing snapshot to show yet",
                        "Live Timing shows the latest race timing collected from the MotoGP timing service. "
                        "No snapshot was found in Hive or in the project CSV files.",
                        "On your computer: run scripts/collect_live_timing.py and the ETL load into "
                        "motogp_dw.motogp_live_timing_typed. On Streamlit Cloud: commit data/raw/motogp_live_timing_latest.csv.",
                        kind="info")
                    st.markdown("**🔎 Data check — why is Live Timing empty?**")
                    diag = live_timing_diagnostics()
                    diag["OK"] = diag["OK"].map({True: "✅", False: "❌"})
                    st.dataframe(diag, **STRETCH, hide_index=True)
                else:
                    live_df = live_df.copy()
                    for col in ["position", "timing_order", "rider_number", "number_of_laps", "last_lap", "status_id"]:
                        if col in live_df.columns:
                            live_df[col] = pd.to_numeric(live_df[col], errors="coerce")
                    if "gap_first" in live_df.columns:
                        live_df["gap_first"] = pd.to_numeric(live_df["gap_first"], errors="coerce")
                    if "on_pit" in live_df.columns:
                        live_df["on_pit"] = live_df["on_pit"].astype(str).str.lower().isin(["true", "1", "yes"])

                    sort_cols = [c for c in ["position", "timing_order"] if c in live_df.columns]
                    if sort_cols:
                        live_df = live_df.sort_values(sort_cols, na_position="last").reset_index(drop=True)

                    first = live_df.iloc[0]
                    event_name = str(first.get("event_name", "MotoGP Event"))
                    session_name = str(first.get("session_name", "Unknown Session"))
                    session_status = str(first.get("session_status", "Unknown"))
                    fetched_value = str(first.get("fetched_at_utc", "Not recorded"))
                    try:
                        fetched_dt = pd.to_datetime(fetched_value, utc=True, errors="coerce")
                        if pd.notna(fetched_dt):
                            fetched_myt = fetched_dt.tz_convert(ZoneInfo("Asia/Kuala_Lumpur"))
                            fetched_label = fetched_myt.strftime("%d %b %Y • %H:%M:%S MYT")
                            age_seconds = max(0, int((pd.Timestamp.now(tz="UTC") - fetched_dt).total_seconds()))
                            age_minutes, age_remaining_seconds = divmod(age_seconds, 60)
                            if age_minutes >= 60:
                                age_hours, age_minutes = divmod(age_minutes, 60)
                                snapshot_age_label = f"{age_hours}h {age_minutes}m ago"
                            else:
                                snapshot_age_label = f"{age_minutes}m {age_remaining_seconds}s ago"
                        else:
                            fetched_label = fetched_value
                            snapshot_age_label = "Age unavailable"
                    except Exception:
                        fetched_label = fetched_value
                        snapshot_age_label = "Age unavailable"

                    st.markdown("""
                    <style>
                    .lt-hero{padding:22px 24px;border-radius:18px;background:linear-gradient(115deg,#171923 0%,#2a1822 52%,#151720 100%);border:1px solid rgba(227,38,69,.48);box-shadow:0 12px 34px rgba(0,0,0,.22);margin:5px 0 16px;}
                    .lt-kicker{font-size:.72rem;letter-spacing:2px;color:#ff8798;font-weight:800;text-transform:uppercase;}
                    .lt-event{font-size:clamp(1.2rem,2.4vw,2rem);font-weight:900;color:#fff;line-height:1.2;margin-top:7px;}
                    .lt-sub{color:#c7c9d3;font-size:.86rem;margin-top:8px;}
                    .lt-status{display:inline-block;margin-top:12px;padding:5px 11px;border-radius:99px;background:rgba(227,38,69,.2);border:1px solid rgba(255,110,130,.45);color:#ffdce2;font-size:.75rem;font-weight:800;letter-spacing:.7px;}
                    .lt-podium{border:1px solid rgba(255,255,255,.12);border-radius:16px;padding:14px;background:linear-gradient(145deg,#20232d,#14161d);min-height:0;}
                    .lt-podium-rank{font-size:.75rem;font-weight:900;letter-spacing:1px;color:#ff8798;}
                    .lt-podium-name{font-size:1.08rem;font-weight:850;color:#fff;margin-top:7px;}
                    .lt-podium-meta{font-size:.8rem;color:#b8bdc9;margin-top:5px;}
                    .lt-podium-time{font-size:1.15rem;font-weight:850;color:#fff;margin-top:13px;font-variant-numeric:tabular-nums;}
                    </style>
                    """, unsafe_allow_html=True)
                    st.markdown(
                        f"""<div class="lt-hero"><div class="lt-kicker">MotoGP • Timing Control</div>
                        <div class="lt-event">{event_name}</div>
                        <div class="lt-sub">Session: <b>{session_name}</b> &nbsp; • &nbsp; Snapshot captured: {fetched_label} ({snapshot_age_label})</div>
                        <div class="lt-status">SESSION STATUS: {session_status.upper()}</div></div>""",
                        unsafe_allow_html=True
                    )

                    st.caption(f"Data source: {live_source}")
                    if st.toggle("🔎 Show data-source check", key="live_diag_toggle"):
                        diag = live_timing_diagnostics()
                        diag["OK"] = diag["OK"].map({True: "✅", False: "❌"})
                        st.dataframe(diag, **STRETCH, hide_index=True)
                    total_riders = len(live_df)
                    classified = live_df[live_df["position"].fillna(-1) > 0].copy() if "position" in live_df.columns else live_df.copy()
                    unclassified_count = total_riders - len(classified)
                    _lap_max = pd.to_numeric(live_df.get("number_of_laps", pd.Series(dtype=float)), errors="coerce").max()
                    max_lap = int(_lap_max) if pd.notna(_lap_max) else 0
                    team_count = live_df["team_name"].nunique() if "team_name" in live_df.columns else 0
                    kpi_tiles([("🏍️", "Riders in snapshot", f"{total_riders:,}", "on the timing screen"),
                               ("📍", "Classified positions", f"{len(classified):,}", "riders with a position"),
                               ("🔄", "Highest lap count", f"{max_lap:,}", "laps completed by the leader"),
                               ("🛠️", "Teams represented", f"{team_count:,}", "teams in this session")], columns=4)
                    if unclassified_count:
                        st.caption(f"{unclassified_count} rider(s) have no classified position in this snapshot and appear at the bottom of the leaderboard.")

                    # Premium MotoGP-style podium cards
                    st.markdown("""
                    <style>
                    .lt-section-kicker{color:#ff526d;font-size:.70rem;font-weight:900;letter-spacing:2.4px;text-transform:uppercase;margin:2px 0 7px}
                    .lt-section-title{font-size:1.55rem;font-weight:900;letter-spacing:-.5px;color:#f7f7fa;margin:0 0 5px}
                    .lt-section-copy{color:#aeb4c2;font-size:.86rem;margin:0 0 16px}
                    .lt-podium-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:15px;margin:12px 0 22px}
                    .lt-podium-card{position:relative;overflow:hidden;min-height:235px;padding:16px 17px 17px;border-radius:17px;
                      background:linear-gradient(145deg,rgba(37,40,51,.98),rgba(17,18,24,.98) 62%,rgba(49,19,29,.96));
                      border:1px solid rgba(255,255,255,.13);box-shadow:0 14px 30px rgba(0,0,0,.30),inset 0 1px 0 rgba(255,255,255,.07);
                      transform:perspective(900px) rotateX(1.5deg);transition:transform .22s ease,border-color .22s ease,box-shadow .22s ease}
                    .lt-podium-card:hover{transform:perspective(900px) rotateX(0deg) translateY(-5px);border-color:rgba(255,64,92,.75);box-shadow:0 18px 36px rgba(0,0,0,.42),0 0 24px rgba(227,38,69,.13)}
                    .lt-podium-card:after{content:"";position:absolute;right:-42px;top:-55px;width:155px;height:155px;border-radius:50%;
                      background:radial-gradient(circle,rgba(239,48,77,.22),rgba(239,48,77,0) 70%);pointer-events:none}
                    .lt-podium-top{display:flex;justify-content:space-between;align-items:center;position:relative;z-index:1}
                    .lt-podium-rank{font-size:.70rem;font-weight:950;letter-spacing:1.7px;color:#ff647c}
                    .lt-podium-number{font-size:1.55rem;font-weight:950;color:rgba(255,255,255,.14);font-style:italic}
                    .lt-podium-main{display:flex;flex-direction:column;align-items:center;text-align:center;gap:10px;margin-top:12px;position:relative;z-index:1}
                    .lt-podium-photo{width:100%;max-width:230px;height:210px;object-fit:contain;object-position:bottom center;border-radius:12px;
                      background:radial-gradient(circle at 50% 35%,rgba(227,38,69,.22),rgba(21,23,32,0) 70%)}
                    .lt-podium-placeholder{width:100%;max-width:230px;height:210px;border-radius:11px;display:flex;align-items:center;justify-content:center;
                      font-size:2.5rem;background:linear-gradient(145deg,#343846,#171922);border:1px solid rgba(255,255,255,.12)}
                    .lt-podium-name{font-size:1.04rem;line-height:1.18;font-weight:950;color:#fff;text-transform:uppercase}
                    .lt-podium-team{font-size:.75rem;color:#b9c0ce;margin-top:7px;line-height:1.35}
                    .lt-podium-time{font-size:1.25rem;font-weight:950;letter-spacing:.2px;color:#fff;margin-top:14px;font-variant-numeric:tabular-nums}
                    .lt-podium-label{font-size:.65rem;color:#8e96a7;text-transform:uppercase;letter-spacing:1.5px;margin-top:2px}
                    .lt-chart-shell{padding:14px 16px 8px;border:1px solid rgba(255,255,255,.10);border-radius:16px;
                      background:linear-gradient(145deg,rgba(29,31,40,.96),rgba(17,18,24,.98));box-shadow:0 12px 28px rgba(0,0,0,.20);margin:8px 0 18px}
                    @media(max-width:800px){.lt-podium-grid{grid-template-columns:1fr}.lt-podium-card{min-height:190px}}
                    </style>
                    """, unsafe_allow_html=True)

                    st.markdown(
                        '<div class="lt-section-kicker">Race snapshot • Live leaderboard</div>'
                        '<div class="lt-section-title">🏆 Podium Spotlight</div>'
                        '<div class="lt-section-copy">The three highest classified riders in the latest stored timing snapshot.</div>',
                        unsafe_allow_html=True
                    )

                    podium = classified.sort_values("position").head(3)
                    if podium.empty:
                        st.info("No classified rider positions are available in this snapshot.")
                    else:
                        rank_labels = {1: "P1 • LEADER", 2: "P2 • CHASER", 3: "P3 • PODIUM"}
                        cards = []
                        for _, rider_row in podium.iterrows():
                            first_name = str(rider_row.get("rider_name", "")).strip()
                            surname = str(rider_row.get("rider_surname", "")).strip()
                            full_name = " ".join(
                                x for x in [first_name, surname] if x and x.lower() != "nan"
                            ) or "Unknown Rider"
                            pos_num = pd.to_numeric(pd.Series([rider_row.get("position")]), errors="coerce").iloc[0]
                            pos = int(pos_num) if pd.notna(pos_num) else 0
                            rider_no = html.escape(str(rider_row.get("rider_number", "—")))
                            team = html.escape(str(rider_row.get("team_name", "Team unavailable")))
                            rider_name = html.escape(full_name)
                            timing = html.escape(str(rider_row.get("lap_time", "—")))
                            src = image_src(get_rider_image(full_name))
                            image_html = (f'<img class="lt-podium-photo" src="{html.escape(src)}" alt="{rider_name}">'
                                          if src else '<div class="lt-podium-placeholder">🏍️</div>')
                            rank_text = rank_labels.get(pos, f"P{pos} • CLASSIFIED")
                            cards.append(
                                f'<div class="lt-podium-card">'
                                f'<div class="lt-podium-top"><span class="lt-podium-rank">{rank_text}</span>'
                                f'<span class="lt-podium-number">#{rider_no}</span></div>'
                                f'<div class="lt-podium-main">{image_html}<div>'
                                f'<div class="lt-podium-name">{rider_name}</div>'
                                f'<div class="lt-podium-team">{team}</div></div></div>'
                                f'<div class="lt-podium-time">{timing}</div>'
                                f'<div class="lt-podium-label">Timing value from API</div></div>'
                            )
                        st.markdown('<div class="lt-podium-grid">' + "".join(cards) + '</div>', unsafe_allow_html=True)

                    # Time-gap chart: real API values only, no fabricated circuit or telemetry.
                    st.markdown(
                        '<div class="lt-section-kicker">Performance comparison</div>'
                        '<div class="lt-section-title">📊 Gap to the Leader</div>'
                        '<div class="lt-section-copy">Compare how far each classified rider is behind P1. A shorter bar means a smaller time gap.</div>',
                        unsafe_allow_html=True
                    )
                    gap_chart_data = classified.copy()
                    if "gap_first" in gap_chart_data.columns:
                        gap_chart_data["gap_first"] = pd.to_numeric(gap_chart_data["gap_first"], errors="coerce")
                        gap_chart_data = gap_chart_data.dropna(subset=["gap_first"])
                        gap_chart_data = gap_chart_data.sort_values(["gap_first", "position"], ascending=[True, True]).head(10)
                        if not gap_chart_data.empty:
                            gap_chart_data["Rider"] = (
                                gap_chart_data.get("rider_name", pd.Series("", index=gap_chart_data.index)).fillna("").astype(str).str.strip()
                                + " " +
                                gap_chart_data.get("rider_surname", pd.Series("", index=gap_chart_data.index)).fillna("").astype(str).str.strip()
                            ).str.strip()
                            fig_gap = px.bar(
                                gap_chart_data.sort_values("gap_first", ascending=True),
                                x="gap_first", y="Rider", orientation="h", color="gap_first",
                                color_continuous_scale=["#27d6a1", "#f6c453", "#ef3555"],
                                hover_data={"position": True, "rider_number": True, "gap_first": ":.3f"},
                                labels={"gap_first": "Gap to leader (seconds)", "Rider": "", "position": "Position", "rider_number": "Rider No."},
                                title="TOP 10 • TIME GAP COMPARISON"
                            )
                            fig_gap.update_layout(
                                height=430, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                                font=dict(color="#e9edf5", family="Arial"),
                                title=dict(font=dict(size=15, color="#f5f6fa")),
                                margin=dict(l=12, r=18, t=55, b=28),
                                coloraxis_showscale=False,
                                xaxis=dict(title="Seconds behind leader", gridcolor="rgba(255,255,255,.09)", zeroline=False),
                                yaxis=dict(title="", gridcolor="rgba(0,0,0,0)", tickfont=dict(size=12)),
                                bargap=.32
                            )
                            fig_gap.update_traces(marker_line_width=0, hovertemplate="<b>%{y}</b><br>Gap: %{x:.3f} s<extra></extra>")
                            st.plotly_chart(fig_gap, **STRETCH, config={"displayModeBar": False})
                            show_chart_guide("live_gap")
                        else:
                            st.info("Gap-to-leader values are not available in this snapshot.")
                    else:
                        st.info("The API did not provide a gap-to-leader field for this snapshot.")

                    st.divider()
                    st.subheader("📡 Live Timing Leaderboard")
                    st.caption("P = classified position. NC / N/A = no positive classified position is available in this snapshot. Gap to Leader = time difference from P1.")
                    f1, f2 = st.columns([1, 2])
                    with f1:
                        team_options = ["All Teams"] + sorted(live_df["team_name"].dropna().astype(str).unique().tolist()) if "team_name" in live_df.columns else ["All Teams"]
                        selected_team = st.selectbox("Filter Team", team_options, key="live_timing_team_filter")
                    with f2:
                        search_rider = st.text_input("Find Rider", placeholder="Type a rider name or number...", key="live_timing_rider_search")
                    leaderboard = live_df.copy()
                    if selected_team != "All Teams" and "team_name" in leaderboard.columns:
                        leaderboard = leaderboard[leaderboard["team_name"].astype(str) == selected_team]
                    if search_rider.strip():
                        searchable = leaderboard.get("rider_name", pd.Series("", index=leaderboard.index)).astype(str) + " " + leaderboard.get("rider_surname", pd.Series("", index=leaderboard.index)).astype(str) + " " + leaderboard.get("rider_number", pd.Series("", index=leaderboard.index)).astype(str)
                        leaderboard = leaderboard[searchable.str.contains(search_rider.strip(), case=False, na=False)]

                    display = leaderboard.copy()
                    if {"rider_name", "rider_surname"}.issubset(display.columns):
                        display["Rider"] = (display["rider_name"].fillna("").astype(str).str.strip() + " " + display["rider_surname"].fillna("").astype(str).str.strip()).str.strip()
                    else:
                        display["Rider"] = display.get("rider_name", "Unknown Rider")
                    display["Position"] = display["position"].apply(lambda x: f"P{int(x)}" if pd.notna(x) and float(x) > 0 else "NC / N/A") if "position" in display.columns else "N/A"
                    display_columns = ["Position", "rider_number", "Rider", "team_name", "lap_time", "number_of_laps", "last_lap_time", "gap_first", "gap_previous", "on_pit"]
                    display_columns = [c for c in display_columns if c in display.columns]
                    display = display[display_columns].rename(columns={"Position":"Position","rider_number":"Rider No.","team_name":"Team","lap_time":"Timing / Total Time","number_of_laps":"Laps","last_lap_time":"Last Lap","gap_first":"Gap to Leader (s)","gap_previous":"Gap to Previous (s)","on_pit":"On Pit Lane"})
                    st.dataframe(display, **STRETCH, hide_index=True, height=520)
                    add_download_csv(leaderboard, "motogp_live_timing_snapshot.csv", "Download Timing Snapshot")

                    # Team performance summary
                    if "team_name" in live_df.columns:
                        st.subheader("🛠️ Team Performance Snapshot")
                        team_source = live_df.copy()
                        if "position" in team_source.columns:
                            team_source["position"] = pd.to_numeric(team_source["position"], errors="coerce")
                            team_source.loc[team_source["position"] <= 0, "position"] = np.nan
                        team_summary = team_source.groupby("team_name", dropna=False).agg(
                            riders=("rider_id", "nunique") if "rider_id" in team_source.columns else ("rider_name", "count"),
                            best_position=("position", "min") if "position" in team_source.columns else ("timing_order", "min"),
                            highest_lap=("number_of_laps", "max") if "number_of_laps" in team_source.columns else ("rider_id", "count")
                        ).reset_index().sort_values("best_position", na_position="last")
                        st.caption(
                            "Best classified position of each team in this snapshot. "
                            "A smaller number means a better result."
                        )
                        team_chart = team_summary.copy()
                        team_chart["best_position"] = pd.to_numeric(team_chart["best_position"], errors="coerce")
                        team_chart = team_chart.dropna(subset=["best_position"]).sort_values(
                            "best_position", ascending=False
                        )
                        if not team_chart.empty:
                            standard_chart(
                                px.bar(
                                    team_chart,
                                    x="best_position",
                                    y="team_name",
                                    orientation="h",
                                    color="riders",
                                    hover_data=["highest_lap"],
                                    labels={
                                        "best_position": "Best position (lower = better)",
                                        "team_name": "Team",
                                        "riders": "Riders",
                                        "highest_lap": "Highest lap",
                                    },
                                    title="Best Position by Team",
                                ),
                                height=max(360, 34 * len(team_chart)),
                                guide="live_team_best",
                            )
                        else:
                            st.info("Team positions are not available in this snapshot.")

                    # Circuit / event showcase. The live endpoint currently exposes event_name,
                    # not a dedicated circuit_name field, so only a clearly mapped venue is shown.
                    st.subheader("🏟️ Grand Prix & Circuit Showcase")
                    circuit_aliases = {
                        "qatar": "Lusail International Circuit",
                        "thai": "Chang International Circuit",
                        "malaysia": "Sepang International Circuit",
                        "malaysian": "Sepang International Circuit",
                        "indonesian": "Mandalika International Street Circuit",
                        "americas": "Circuit of the Americas",
                        "spanish": "Circuito de Jerez",
                        "italian": "Mugello Circuit",
                        "dutch": "TT Circuit Assen",
                        "german": "Sachsenring",
                        "british": "Silverstone Circuit",
                        "austrian": "Red Bull Ring",
                    }
                    event_lower = event_name.lower()
                    circuit_name = next((venue for token, venue in circuit_aliases.items() if token in event_lower), None)
                    if circuit_name:
                        photo_url, layout_url = get_circuit_images(circuit_name)
                        image_left, image_right = st.columns(2)
                        with image_left:
                            st.markdown(f"**{circuit_name} — Circuit Photo**")
                            if photo_url:
                                st.image(photo_url, **STRETCH)
                            else:
                                st.info("Circuit photograph was not found in the image source.")
                        with image_right:
                            st.markdown("**Track Layout**")
                            if layout_url:
                                st.image(layout_url, **STRETCH)
                            else:
                                st.info("Track layout was not found in the image source.")
                    else:
                        st.info(f"Event received from API: {event_name}. The Live Timing table does not include a dedicated circuit field, so a circuit image is not guessed for this event.")

                    st.divider()
                    st.subheader("🕒 Snapshot Details & Data Notes")
                    note1, note2 = st.columns(2)
                    with note1:
                        st.write(f"**Captured at:** {fetched_label}")
                        st.write(f"**Snapshot age:** {snapshot_age_label}")
                        st.write(f"**Event:** {event_name}")
                        st.write(f"**Session:** {session_name}")
                        st.write(f"**Session status:** {session_status}")
                    with note2:
                        st.info("The MYT clock above updates every second. Race timing is the latest stored snapshot (Hive locally, CSV on Streamlit Cloud), not a continuous live stream. “Reload Timing Snapshot” only reloads the stored snapshot; run the MotoGP collector and ETL/Hive load process first to create a newer snapshot.")
                    st.caption("Source: MotoGP timing-gateway/livetiming-lite response collected by the project ETL and stored in motogp_dw.motogp_live_timing_typed.")
            except Exception as error:
                friendly_error("Live Timing could not be displayed",
                               "Something in the timing snapshot has an unexpected format, so this section was skipped. The rest of the dashboard still works.",
                               "Press ↻ Refresh Snapshot or collect a new snapshot.", error=error)

        auto_refresh = st.toggle("Auto-refresh every 30 seconds", value=True, key="live_timing_auto_refresh")
        try:
            if auto_refresh and hasattr(st, "fragment"):
                st.fragment(run_every=30)(_render_live_board)()
            else:
                _render_live_board()
        except Exception as error:
            friendly_error("Live Timing could not be displayed",
                           "Something in the timing snapshot has an unexpected format, so this section was skipped. The rest of the dashboard still works.",
                           "Press ↻ Refresh Snapshot or collect a new snapshot.", error=error)

    with tab_latest:
        # LATEST RESULTS — HOME DASHBOARD SECTION (same data as page 11)
        st.header("🏆 Latest Results — 2026 Season")
        st.caption("Completed Sprint and Grand Prix classifications. Standings use the official MotoGP points scale applied to each classified position.")
        try:
            latest_data_home = get_latest_data()
            render_latest_results(latest_data_home, key_prefix="home_latest", compact=True)
        except Exception as error:
            friendly_error("Latest Results could not be displayed",
                           "The 2026 results file has an unexpected format, so this tab was skipped. The other tabs still work.",
                           "Check data/raw/motogp_latest_results_2026.csv (or the Hive latest-results table).", error=error)




# =========================================================
# 02 INDIVIDUAL RIDER ANALYSIS
# =========================================================
elif page == "02. Individual Rider Analysis":
    page_header("Individual Rider Analysis", "Career form, finishing distribution, circuit strengths and 3D race trajectories for any rider.", "Race & Performance", ["Rider deep-dive"])
    page_intro('How good is a specific rider, where are they strongest, and how did their career develop?',
               'Choose a rider (and optionally filter seasons / Race vs Sprint), then move through the tabs from Season Form to the 3D views.')
    riders = sorted(rider_df["rider_name"].dropna().unique()) if "rider_name" in rider_df else []
    if not riders:
        st.warning("Rider data is unavailable.")
    else:
        chosen = st.selectbox("Select Rider", riders)
        history = valid_df[valid_df["rider_name"] == chosen].copy()
        seasons = sorted(history["season_year"].dropna().astype(int).unique())
        c1, c2 = st.columns(2)
        with c1:
            selected_seasons = st.multiselect("Season", seasons, default=seasons)
        with c2:
            selected_sessions = st.multiselect("Session", ["RAC", "SPR"], default=["RAC", "SPR"])
        history = history[
            history["season_year"].isin(selected_seasons)
            & history["session_type"].isin(selected_sessions)
        ]
        profile = rider_df[rider_df["rider_name"] == chosen]
        entries = metric_or_zero(profile, "total_entries")
        points = metric_or_zero(profile, "total_points")
        podiums = metric_or_zero(profile, "podium_finishes")
        avg_pos = history["position"].mean() if not history.empty else np.nan
        img = get_rider_image(chosen)
        p1, p2 = st.columns([1, 3])
        with p1:
            if img:
                st.image(str(img), **STRETCH)
            else:
                rider_placeholder(chosen)
        with p2:
            st.subheader(chosen)
            _wins = int((history["position"] == 1).sum()) if not history.empty else 0
            _team = history.sort_values("session_date")["team_name"].dropna().iloc[-1] \
                if "team_name" in history and history["team_name"].notna().any() and "session_date" in history else ""
            if _team:
                st.caption(f"Latest team: {_team}")
            kpi_tiles([("⭐", "Points", fmt(points), "career total"),
                       ("🏁", "Entries", fmt(entries), "races + sprints"),
                       ("🥇", "Wins", fmt(_wins), "in selected filters"),
                       ("🏆", "Podiums", fmt(podiums), "top-3 finishes"),
                       ("📈", "Avg position", f"{avg_pos:.2f}" if pd.notna(avg_pos) else "N/A", "lower is better")], columns=5)

        if history.empty:
            st.info("No rider records for the selected filters.")
        else:
            by_season = history.groupby("season_year", as_index=False).agg(
                points=("points", "sum"),
                avg_position=("position", "mean"),
                wins=("position", lambda x: (x == 1).sum()),
                podiums=("position", lambda x: (x <= 3).sum())
            )
            rider_tabs = st.tabs(["📈 Season Form", "🎯 Profile", "📊 Distribution", "🏁 Circuits & Speed", "🎞️ Animation & 3D", "🗂️ Data"])
            with rider_tabs[0]:
                st.subheader("Championship Points Trend")
                standard_chart(px.line(by_season, x="season_year", y="points", markers=True), guide="rider_points_trend", insight=insight_text(lambda: f"{chosen}'s best season in this selection: {int(by_season.loc[by_season['points'].idxmax(), 'season_year'])} ({fmt(by_season['points'].max())} points)."))
                st.subheader("Wins and Podiums by Season")
                standard_chart(px.bar(by_season, x="season_year", y=["wins", "podiums"], barmode="group"), guide="rider_wins_podiums")

            with rider_tabs[1]:
                st.subheader("Rider KPI Radar")
                radar_values = {
                    "Points": points,
                    "Podiums": podiums,
                    "Wins": int((history["position"] == 1).sum()),
                    "Top 10": int((history["position"] <= 10).sum()),
                    "Entries": len(history)
                }
                radar = pd.DataFrame({"KPI": list(radar_values.keys()), "Value": list(radar_values.values())})
                # Min-max scale only for visual comparison; raw values remain in hover.
                max_value = max(radar["Value"].max(), 1)
                radar["Normalized"] = radar["Value"] / max_value * 100
                fig = px.line_polar(radar, r="Normalized", theta="KPI", line_close=True,
                                    hover_data={"Value": True, "Normalized": False})
                fig.update_traces(fill="toself")
                standard_chart(fig, guide="rider_radar")

            with rider_tabs[2]:
                st.subheader("Finishing Position — Box and Whisker")
                standard_chart(px.box(history, x="session_type", y="position", color="session_type",
                                      points="all", labels={"position": "Finishing Position"}), guide="rider_box")
                st.subheader("Finishing Position Histogram")
                standard_chart(px.histogram(history, x="position", nbins=20,
                                             labels={"position": "Finishing Position"}), guide="rider_hist")
            with rider_tabs[3]:
                st.subheader("Average Speed by Season")
                speed = history[history["average_speed_kmh"] > 0].groupby("season_year", as_index=False).agg(
                    average_speed=("average_speed_kmh", "mean")
                )
                if not speed.empty:
                    standard_chart(px.line(speed, x="season_year", y="average_speed", markers=True), guide="rider_speed")
                st.subheader("Circuit Performance")
                circuits = history.groupby("circuit_name", as_index=False).agg(
                    points=("points", "sum"), avg_position=("position", "mean"),
                    entries=("position", "count")
                ).sort_values("points", ascending=False).head(15)
                standard_chart(px.bar(circuits.sort_values("points"), x="points", y="circuit_name",
                                      orientation="h", hover_data=["avg_position", "entries"]), guide="rider_circuits", insight=insight_text(lambda: f"Strongest circuit for {chosen}: {circuits.iloc[0]['circuit_name']} ({fmt(circuits.iloc[0]['points'])} points, average finish P{circuits.iloc[0]['avg_position']:.1f})."))

            with rider_tabs[4]:
                # ---------- Animated rider + 3D views ----------

                st.subheader("🏍️ Rider Race Run — Animation")
                run = history.dropna(subset=["position"]).copy()
                if "session_date" in run.columns:
                    run = run.sort_values(["session_date", "session_type"])
                run = run.reset_index(drop=True)
                run["race_no"] = np.arange(1, len(run) + 1)
                if len(run) >= 2:
                    run["label"] = (run["season_year"].astype(int).astype(str) + " · " +
                                    run.get("event_name", run["circuit_name"]).astype(str) + " · " + run["session_type"].astype(str))
                    idx = np.unique(np.linspace(0, len(run) - 1, min(len(run), 120)).astype(int))
                    fig = go.Figure(
                        data=[
                            go.Scatter(x=run["race_no"], y=run["position"], mode="lines",
                                       line=dict(color="rgba(255,255,255,.18)", width=2, dash="dot"),
                                       hoverinfo="skip", name="Full season path"),
                            go.Scatter(x=run["race_no"][:1], y=run["position"][:1], mode="lines",
                                       line=dict(color="#e32645", width=5), name="Trail"),
                            go.Scatter(x=run["race_no"][:1], y=run["position"][:1], mode="text", text=["🏍️"],
                                       textfont=dict(size=36), hovertext=run["label"][:1], name="Rider"),
                        ],
                        frames=[go.Frame(name=str(i), traces=[1, 2], data=[
                            go.Scatter(x=run["race_no"][: i + 1], y=run["position"][: i + 1], mode="lines",
                                       line=dict(color="#e32645", width=5)),
                            go.Scatter(x=[run["race_no"][i]], y=[run["position"][i]], mode="text", text=["🏍️"],
                                       textfont=dict(size=36),
                                       hovertext=[f"{run['label'][i]} → P{int(run['position'][i])}"]),
                        ]) for i in idx],
                    )
                    fig.update_layout(
                        title=f"{chosen} — finishing position race by race (P1 at the top)",
                        xaxis=dict(title="Race number", range=[0, len(run) + 1]),
                        yaxis=dict(title="Finishing position", autorange="reversed",
                                   range=[max(run["position"].max(), 20) + 1, 0]),
                        showlegend=False,
                        updatemenus=[dict(type="buttons", x=0.0, y=1.18, direction="left", buttons=[
                            dict(label="▶ Play", method="animate", args=[None, dict(
                                frame=dict(duration=120, redraw=True), fromcurrent=True, transition=dict(duration=60))]),
                            dict(label="⏸ Pause", method="animate", args=[[None], dict(
                                frame=dict(duration=0, redraw=False), mode="immediate")]),
                        ])],
                        sliders=[dict(currentvalue=dict(prefix="Race #"), pad=dict(t=40), steps=[
                            dict(label=str(int(run["race_no"][i])), method="animate",
                                 args=[[str(i)], dict(mode="immediate", frame=dict(duration=0, redraw=True))])
                            for i in idx])],
                    )
                    standard_chart(fig, height=520, guide="rider_animation")

                    st.subheader("🧊 3D Rider Trajectory")
                    run3d = run.copy()
                    run3d["season_label"] = run3d["season_year"].astype(int)
                    run3d["points_f"] = pd.to_numeric(run3d["points"], errors="coerce").fillna(0)
                    fig3d = go.Figure(go.Scatter3d(
                        x=run3d["race_no"], y=run3d["season_label"], z=run3d["position"],
                        mode="lines+markers", hovertext=run3d["label"],
                        line=dict(color=run3d["position"], colorscale="RdYlGn_r", width=6),
                        marker=dict(size=4 + run3d["points_f"] / 4, color=run3d["position"],
                                    colorscale="RdYlGn_r", showscale=True, colorbar=dict(title="Position")),
                    ))
                    fig3d.update_layout(scene=dict(
                        xaxis_title="Race number", yaxis_title="Season",
                        zaxis=dict(title="Position (P1 on top)", autorange="reversed"),
                        camera=dict(eye=dict(x=1.6, y=-1.6, z=0.8))),
                        title="Race number × Season × Finishing position")
                    standard_chart(fig3d, height=600, guide="rider_3d", insight=insight_text(lambda: f"{chosen}: {int((run3d['position'] == 1).sum())} wins and {int((run3d['position'] <= 3).sum())} podiums across {len(run3d)} classified races shown here."))

                    piv = history.pivot_table(index="circuit_name", columns="season_year",
                                              values="position", aggfunc="mean")
                    if piv.shape[0] >= 2 and piv.shape[1] >= 2:
                        st.subheader("🏔️ 3D Circuit Performance Surface")
                        surf = go.Figure(go.Surface(z=piv.values, x=[int(c) for c in piv.columns], y=list(piv.index),
                                                    colorscale="RdYlGn_r", colorbar=dict(title="Avg pos")))
                        surf.update_layout(scene=dict(xaxis_title="Season", yaxis_title="Circuit",
                                                      zaxis=dict(title="Avg position", autorange="reversed")),
                                           title="Average finishing position per circuit and season")
                        if st.toggle("Show as a simple 2D heatmap (easier to read)", key="rider_surface_2d"):
                            heat = px.imshow(piv, color_continuous_scale="RdYlGn_r", text_auto=".1f", aspect="auto",
                                             labels={"x": "Season", "y": "Circuit", "color": "Avg position"},
                                             title="Average finishing position per circuit and season (lower = better)")
                            standard_chart(heat, height=max(420, 28 * len(piv) + 120),
                                           insight="Same data as the 3D surface: each cell is one circuit in one season. Green cells = strong results, red cells = weak results.")
                        else:
                            standard_chart(surf, height=620, guide="rider_surface")
                    st.caption("Drag to rotate the 3D charts. Press Play to watch the rider through the season.")
                else:
                    st.info("At least two classified races are needed for the animation and 3D views.")

            with rider_tabs[5]:
                add_download_csv(history, f"{normalize_rider_name(chosen)}_rider_history.csv")
                show_table(by_season)

# =========================================================
# 03 TEAM ANALYSIS
# =========================================================
elif page == "03. Team Analysis":
    page_header("Team Performance Centre", "Team profiles, rider line-ups and season-by-season points progression.", "Race & Performance", ["2020–2026"])
    page_intro('Which teams score the most points, who rides for them, and how did they change over the seasons?',
               'Pick a season or All Seasons. Team cards show the line-up; the charts below compare all teams.')

    required_team_fields = {"team_name", "season_year", "rider_name", "points"}
    if required_team_fields.issubset(raw_df.columns):
        team_data = valid_df.copy()
        team_data["season_year"] = pd.to_numeric(team_data["season_year"], errors="coerce")
        team_data["points"] = pd.to_numeric(team_data["points"], errors="coerce").fillna(0)
        team_data = team_data.dropna(subset=["team_name", "season_year"])
        team_data["season_year"] = team_data["season_year"].astype(int)
        team_data = team_data[team_data["season_year"].between(2020, 2026)]

        if team_data.empty:
            st.warning("No team records are available for seasons 2020–2026.")
        else:
            # Animated hero banner: visual enhancement only; all statistics remain Hive-backed.
            st.markdown("""
            <style>
            [data-testid="stImage"] img { max-height: 220px; width: 100%; object-fit: contain; border-radius: 10px; }
            @keyframes teamGlow {
                0% { box-shadow: 0 0 8px rgba(227,38,69,.12); }
                50% { box-shadow: 0 0 24px rgba(227,38,69,.34); }
                100% { box-shadow: 0 0 8px rgba(227,38,69,.12); }
            }
            .team-hero {
                padding: 20px 22px; border-radius: 16px; margin: 4px 0 18px;
                background: linear-gradient(110deg,#171923 0%,#29202a 55%,#171923 100%);
                border: 1px solid rgba(227,38,69,.38);
                animation: teamGlow 3.2s ease-in-out infinite;
            }
            .team-hero-title { color: white; font-size: 1.35rem; font-weight: 850; }
            .team-hero-sub { color: #c5c7d1; font-size: .88rem; margin-top: 5px; }
            .team-kpi-grid {
                display: grid;
                grid-template-columns: repeat(3, minmax(0, 1fr));
                gap: 9px;
                width: 100%;
                margin-top: 13px;
            }
            .team-kpi-card {
                min-width: 0;
                min-height: 92px;
                padding: 13px 10px 12px;
                border: 1px solid rgba(255,255,255,.12);
                border-top: 3px solid #e32645;
                border-radius: 14px;
                background: linear-gradient(145deg, #1d1e26, #15161c);
                box-sizing: border-box;
                overflow: hidden;
            }
            .team-kpi-label {
                color: #aeb5c5;
                font-size: clamp(11px, 1vw, 13px);
                line-height: 1.3;
                margin-bottom: 8px;
                white-space: nowrap;
            }
            .team-kpi-value {
                color: #ffffff;
                font-size: clamp(17px, 2.05vw, 27px);
                line-height: 1.15;
                font-weight: 850;
                letter-spacing: -.5px;
                white-space: nowrap;
                overflow: visible;
                text-overflow: clip;
                font-variant-numeric: tabular-nums;
            }
            @media (max-width: 1100px) {
                .team-kpi-grid { gap: 6px; }
                .team-kpi-card { padding: 11px 7px; }
                .team-kpi-value { font-size: clamp(15px, 1.7vw, 22px); }
            }
            @media (max-width: 700px) {
                .team-kpi-grid { gap: 5px; }
                .team-kpi-card { min-height: 82px; padding: 10px 6px; }
                .team-kpi-value { font-size: clamp(14px, 4vw, 19px); }
            }
            </style>
            <div class="team-hero">
              <div class="team-hero-title">🏆 TEAM CHAMPIONSHIP • 2020–2026</div>
              <div class="team-hero-sub">Explore team history, rider line-ups and points progression.</div>
            </div>
            """, unsafe_allow_html=True)

            season_values = sorted(team_data["season_year"].unique().tolist())
            selected_team_season = st.selectbox(
                "Select Season", ["All Seasons"] + season_values, key="team_analysis_season"
            )
            display_data = team_data.copy()
            if selected_team_season != "All Seasons":
                display_data = display_data[display_data["season_year"] == selected_team_season]

            team_summary = display_data.groupby("team_name", as_index=False).agg(
                total_points=("points", "sum"),
                total_entries=("rider_name", "count"),
                riders=("rider_name", "nunique")
            ).sort_values("total_points", ascending=False)

            total_team_points = int(display_data["points"].sum())
            total_teams = display_data["team_name"].nunique()
            total_rider_entries = len(display_data)
            _top_team = team_summary.iloc[0] if not team_summary.empty else None
            kpi_tiles([("🛠️", "Teams", fmt(total_teams), "in the selection"),
                       ("🏍️", "Rider entries", fmt(total_rider_entries), "race + sprint starts"),
                       ("⭐", "Championship points", fmt(total_team_points), "scored by all teams"),
                       ("🏆", "Top team", str(_top_team["team_name"]) if _top_team is not None else "—",
                        f"{fmt(_top_team['total_points'])} pts" if _top_team is not None else "")], columns=4)

            st.subheader("📸 Team Gallery & Rider Line-up")
            st.caption(
                "Rider rosters are deduplicated by rider. In All Seasons mode, each rider "
                "is assigned only to their latest recorded team, preventing former-team duplicates."
            )

            # A rider can change teams across seasons. Use the latest team assignment
            # in All Seasons mode rather than showing the same rider for old and new teams.
            if selected_team_season == "All Seasons":
                roster_source = team_data.sort_values("season_year").drop_duplicates(
                    subset=["rider_name"], keep="last"
                )
            else:
                roster_source = display_data.sort_values("season_year").drop_duplicates(
                    subset=["rider_name"], keep="last"
                )

            for row_start in range(0, min(len(team_summary), 12), 3):
                card_cols = st.columns(3)
                for col, (_, team_row) in zip(card_cols, team_summary.iloc[row_start:row_start + 3].iterrows()):
                    team_name = str(team_row["team_name"])
                    with col:
                        with st.container(border=True):
                            st.markdown(f"**{team_name}**")
                            _team_con = (team_data.loc[team_data["team_name"] == team_name, "constructor_name"].dropna()
                                         if "constructor_name" in team_data.columns else pd.Series(dtype=str))
                            show_team_logo(team_name, _team_con.iloc[-1] if len(_team_con) else None)

                            team_riders = roster_source[roster_source["team_name"].astype(str) == team_name]
                            team_riders = team_riders.drop_duplicates(subset=["rider_name"], keep="last")
                            if not team_riders.empty:
                                rider_cols = st.columns(min(2, len(team_riders)))
                                for rider_col, (_, rider_row) in zip(rider_cols, team_riders.head(2).iterrows()):
                                    rider_name = str(rider_row["rider_name"]).strip()
                                    with rider_col:
                                        show_rider_photo(rider_name, height=190, caption=rider_name)
                            else:
                                st.caption("No rider roster recorded for this team in the latest selected data.")

                            st.markdown(
                                f"""
                                <div class="team-kpi-grid">
                                  <div class="team-kpi-card">
                                    <div class="team-kpi-label">Points</div>
                                    <div class="team-kpi-value">{fmt(team_row["total_points"])}</div>
                                  </div>
                                  <div class="team-kpi-card">
                                    <div class="team-kpi-label">Entries</div>
                                    <div class="team-kpi-value">{fmt(team_row["total_entries"])}</div>
                                  </div>
                                  <div class="team-kpi-card">
                                    <div class="team-kpi-label">Riders (selected roster)</div>
                                    <div class="team-kpi-value">{team_riders["rider_name"].nunique() if not team_riders.empty else 0}</div>
                                  </div>
                                </div>
                                """,
                                unsafe_allow_html=True
                            )

            st.divider()
            st.subheader("📊 Team Championship Ranking")
            standard_chart(px.bar(
                team_summary.sort_values("total_points"),
                x="total_points", y="team_name", orientation="h",
                color="total_points", text="total_points", color_continuous_scale="Turbo",
                labels={"total_points": "Championship Points", "team_name": "Team"},
                title=f"Team points — {selected_team_season}"
            ), guide="team_ranking", insight=insight_text(lambda: f"{team_summary.iloc[0]['team_name']} tops the table with {fmt(team_summary.iloc[0]['total_points'])} points."))

            st.subheader("🎞️ Animated Team Points by Season")
            season_team = team_data.groupby(["season_year", "team_name"], as_index=False).agg(
                total_points=("points", "sum")
            )
            if not season_team.empty:
                max_points = max(float(season_team["total_points"].max()), 1.0)
                animated_fig = px.bar(
                    season_team.sort_values(["season_year", "total_points"]),
                    x="total_points", y="team_name", orientation="h",
                    color="team_name", animation_frame="season_year",
                    animation_group="team_name",
                    range_x=[0, max_points * 1.15],
                    title="Season-by-season team championship points",
                    labels={"total_points": "Championship Points", "team_name": "Team"}
                )
                animated_fig.update_layout(
                    height=560, margin=dict(l=20, r=20, t=65, b=20),
                    yaxis={"categoryorder": "total ascending"},
                    legend_title_text="Team"
                )
                st.plotly_chart(animated_fig, **STRETCH, theme=None)
                show_chart_guide("team_animated")

            st.subheader("📈 Team Performance Trend")
            trend_data = season_team.copy()
            if not trend_data.empty:
                standard_chart(px.line(
                    trend_data, x="season_year", y="total_points", color="team_name",
                    markers=True, hover_data=["total_points"],
                    labels={"season_year": "Season", "total_points": "Points", "team_name": "Team"}
                ), height=480, guide="team_trend")

            left, right = st.columns(2)
            with left:
                st.subheader("Team Points Treemap")
                standard_chart(px.treemap(team_summary, path=["team_name"], values="total_points"), guide="team_treemap")
            with right:
                st.subheader("Team Performance Bubble Chart")
                standard_chart(px.scatter(
                    team_summary, x="total_entries", y="total_points",
                    size="total_points", color="team_name", hover_name="team_name",
                    size_max=48, labels={"total_entries": "Rider Entries", "total_points": "Points"}
                ), guide="team_bubble")

            st.subheader("Team Performance Data")
            show_table(team_summary)
            add_download_csv(display_data, "motogp_team_analysis_selected_season.csv")
    else:
        st.warning("Team analysis needs team_name, season_year, rider_name and points fields in the Hive results.")

# =========================================================
# 04 CONSTRUCTOR ANALYSIS
# =========================================================
elif page == "04. Constructor Analysis":
    page_header("Constructor Analysis", "Which manufacturers dominate the grid, and how concentrated the points really are.", "Race & Performance", ["Manufacturers"])
    page_intro('Which motorcycle manufacturers dominate MotoGP, and how concentrated is their success?',
               'Read the ranking first, then the Pareto chart to see how few brands earn most of the points.')
    if {"constructor_name", "total_points"}.issubset(constructor_df.columns):
        constructors = constructor_df.groupby("constructor_name", as_index=False).agg(
            total_points=("total_points", "sum"),
            total_entries=("total_entries", "sum") if "total_entries" in constructor_df else ("total_points", "count")
        ).sort_values("total_points", ascending=False)
        st.subheader("Constructor Championship Ranking")
        standard_chart(px.bar(constructors, x="constructor_name", y="total_points"), guide="constructor_ranking")
        st.subheader("Constructor Pareto Analysis")
        pareto = constructors.copy()
        total = pareto["total_points"].sum()
        pareto["cumulative_percentage"] = (
            pareto["total_points"].cumsum() / total * 100 if total else 0
        )
        fig = go.Figure()
        fig.add_bar(x=pareto["constructor_name"], y=pareto["total_points"], name="Points")
        fig.add_scatter(x=pareto["constructor_name"], y=pareto["cumulative_percentage"],
                        name="Cumulative %", yaxis="y2", mode="lines+markers")
        fig.update_layout(yaxis2=dict(overlaying="y", side="right", range=[0, 100],
                                      title="Cumulative Percentage"))
        standard_chart(fig, guide="constructor_pareto", insight=insight_text(lambda: f"{int((pareto['cumulative_percentage'] < 80).sum()) + 1} of {len(pareto)} manufacturers together earn 80% of all points."))
        show_table(constructors)
        add_download_csv(constructors, "motogp_constructor_analysis.csv")
        try:
            render_constructor_extra(valid_df)
        except Exception as error:
            friendly_error("Some extra charts could not be drawn",
                           "An additional chart hit an unexpected data format and was skipped.", error=error)

    else:
        st.warning("Required constructor fields are not available.")

# =========================================================
# 05 RACE RESULTS
# =========================================================
elif page == "05. Race Results":
    page_header("Race Results Explorer", "Filter every classified Grand Prix and Sprint by season, session and event.", "Race & Performance", ["Race + Sprint"])
    page_intro('What exactly happened in each race and sprint?',
               'Filter by season, session and event; the classification table updates and can be downloaded as CSV.')
    data = valid_df.copy()
    f1, f2, f3 = st.columns(3)
    years = sorted(data["season_year"].dropna().astype(int).unique())
    with f1:
        year = st.selectbox("Season", ["All"] + years)
    with f2:
        session = st.selectbox("Session", ["All", "RAC", "SPR"])
    with f3:
        event_options = sorted(data["event_name"].dropna().unique()) if "event_name" in data else []
        event = st.selectbox("Event", ["All"] + event_options)
    if year != "All":
        data = data[data["season_year"] == year]
    if session != "All":
        data = data[data["session_type"] == session]
    if event != "All":
        data = data[data["event_name"] == event]
    _winners = data[data["position"] == 1] if "position" in data else data.iloc[0:0]
    kpi_tiles([("🗄️", "Result records", fmt(len(data)), "after filters"),
               ("🏁", "Events", fmt(data["event_name"].nunique()) if "event_name" in data else "—", "Grand Prix in selection"),
               ("🎖️", "Different winners", fmt(_winners["rider_name"].nunique()) if "rider_name" in data else "—", "race + sprint"),
               ("⭐", "Points awarded", fmt(data["points"].sum()) if "points" in data else "—", "in selection")], columns=4)
    if "session_date" in data and "points" in data:
        timeline = data.groupby("session_date", as_index=False).agg(points=("points", "sum")).dropna()
        st.subheader("Race Timeline")
        if not timeline.empty:
            standard_chart(px.line(timeline, x="session_date", y="points", markers=True), guide="results_timeline")
    if {"session_type", "rider_name"}.issubset(data.columns):
        st.subheader("Session Type Distribution")
        counts = data["session_type"].value_counts().rename_axis("session_type").reset_index(name="records")
        standard_chart(px.pie(counts, names="session_type", values="records", hole=.45), guide="results_session_pie")
    try:
        render_results_extra(data)
    except Exception as error:
        friendly_error("Some extra charts could not be drawn",
                       "An additional chart hit an unexpected data format and was skipped.", error=error)
    st.subheader("Race Classification")
    result_cols = ["season_year", "event_name", "session_type", "rider_name",
                   "constructor_name", "position", "points", "status"]
    show_table(data.sort_values(["session_date", "position"], na_position="last")
               if "session_date" in data else data, result_cols)
    add_download_csv(data, "motogp_filtered_race_results.csv")

# =========================================================
# 06 CIRCUIT ANALYSIS
# =========================================================
elif page == "06. Circuit Analysis":
    page_header("Circuit Gallery & Performance", "Every circuit in the dataset by season, with real photos and track maps from Wikipedia / Wikimedia Commons. Missing images are flagged, never invented.", "Race & Performance", ["Circuits"])
    page_intro('How do the circuits differ in speed and results, and how did that change by season?',
               'Choose a season for the gallery, then scroll down for the comparison, 3D and animated circuit charts.')

    if {"circuit_name", "season_year"}.issubset(valid_df.columns):
        circuit_year_data = valid_df.copy()
        circuit_year_data["season_year"] = pd.to_numeric(circuit_year_data["season_year"], errors="coerce")
        circuit_year_data = circuit_year_data.dropna(subset=["season_year", "circuit_name"])
        circuit_year_data["season_year"] = circuit_year_data["season_year"].astype(int)
        available_years = sorted(circuit_year_data["season_year"].unique().tolist())

        if available_years:
            selected_year = st.selectbox(
                "Select Season",
                available_years,
                index=len(available_years) - 1,
                key="circuit_gallery_year"
            )
            circuit_year_data = circuit_year_data[
                circuit_year_data["season_year"] == selected_year
            ]

            circuit_summary = circuit_year_data.groupby(
                ["season_year", "circuit_name"], as_index=False
            ).agg(
                total_points=("points", "sum"),
                average_position=("position", "mean"),
                total_entries=("position", "count"),
                average_speed=("average_speed_kmh", "mean")
            ).sort_values(["season_year", "circuit_name"])

            st.subheader(f"Circuit Performance Overview — {selected_year}")
            _fast = circuit_summary.dropna(subset=["average_speed"])
            kpi_tiles([("📅", "Selected season", str(selected_year), "change it above"),
                       ("🏟️", "Circuits", f"{circuit_year_data['circuit_name'].nunique():,}", "on the calendar"),
                       ("🗄️", "Race records", f"{len(circuit_year_data):,}", "results this season"),
                       ("⚡", "Fastest circuit", str(_fast.loc[_fast["average_speed"].idxmax(), "circuit_name"]) if not _fast.empty else "—",
                        f"{_fast['average_speed'].max():.1f} km/h average" if not _fast.empty else "")], columns=4)

            st.subheader(f"Circuit Gallery — {selected_year} Season")
            season_circuits = circuit_summary[
                circuit_summary["season_year"] == selected_year
            ]
            with st.expander(
                f"🏁 {selected_year} Season • {len(season_circuits)} circuits",
                expanded=True
            ):
                for offset in range(0, len(season_circuits), 2):
                    pair = season_circuits.iloc[offset:offset + 2]
                    cols = st.columns(2)
                    for col, (_, circuit_row) in zip(cols, pair.iterrows()):
                        circuit_name = str(circuit_row["circuit_name"])
                        photo_url, layout_url = get_circuit_images(circuit_name)
                        with col:
                            st.markdown(f"#### {circuit_name}")
                            image_cols = st.columns(2)
                            with image_cols[0]:
                                st.caption("Circuit photo")
                                if photo_url:
                                    try:
                                        st.image(photo_url, **STRETCH, caption="Wikimedia Commons / Wikipedia")
                                    except Exception:
                                        st.info("Photo link could not be loaded.")
                                else:
                                    st.info("Photo not found automatically. Use the direct image search below.")
                                    st.markdown(f"[Find real circuit photos on Wikimedia Commons](https://commons.wikimedia.org/w/index.php?search={requests.utils.quote(circuit_name + ' circuit')}&title=Special:MediaSearch&type=image)")
                            with image_cols[1]:
                                st.caption("Track layout")
                                if layout_url:
                                    try:
                                        st.image(layout_url, **STRETCH, caption="Wikipedia / Wikimedia Commons")
                                    except Exception:
                                        st.info("Track map link could not be loaded.")
                                else:
                                    st.info("Track map not found automatically. Use the direct layout search below.")
                                    st.markdown(f"[Find the real track layout on Wikimedia Commons](https://commons.wikimedia.org/w/index.php?search={requests.utils.quote(circuit_name + ' circuit map layout')}&title=Special:MediaSearch&type=image)")
                            x1, x2, x3 = st.columns(3)
                            x1.metric("Entries", fmt(circuit_row["total_entries"]))
                            x2.metric("Avg Position", f"{circuit_row['average_position']:.2f}" if pd.notna(circuit_row["average_position"]) else "N/A")
                            x3.metric("Points", fmt(circuit_row["total_points"]))
                            st.divider()

            st.subheader("Circuit Performance Comparison")
            chart_data = circuit_summary.copy()
            chart_data["Season-Circuit"] = chart_data["season_year"].astype(str) + " · " + chart_data["circuit_name"]
            standard_chart(px.bar(chart_data.sort_values("total_entries"), x="total_entries", y="Season-Circuit",
                                  color="average_position", orientation="h", hover_data=["total_points", "average_speed"],
                                  title="Entries by Circuit and Season", color_continuous_scale="Turbo"), height=max(430, 28 * len(chart_data)), guide="circuit_compare")
            st.subheader("🧊 3D Circuit Map — Entries × Speed × Position")
            allc = valid_df.dropna(subset=["circuit_name", "season_year"]).copy()
            allc["season_year"] = allc["season_year"].astype(int)
            agg3 = allc.groupby("circuit_name", as_index=False).agg(
                entries=("position", "count"), avg_pos=("position", "mean"),
                avg_speed=("average_speed_kmh", lambda x: x[x > 0].mean()),
                points=("points", "sum")).dropna(subset=["avg_speed"])
            if not agg3.empty:
                f3 = px.scatter_3d(agg3, x="entries", y="avg_speed", z="avg_pos", color="avg_pos",
                                   size=agg3["points"].clip(lower=1), hover_name="circuit_name", size_max=34,
                                   color_continuous_scale="Turbo",
                                   labels={"entries": "Entries", "avg_speed": "Avg speed (km/h)", "avg_pos": "Avg position"})
                f3.update_layout(scene=dict(zaxis=dict(autorange="reversed")))
                standard_chart(f3, height=600, guide="circuit_3d", insight=insight_text(lambda: f"Fastest circuit on average: {agg3.loc[agg3['avg_speed'].idxmax(), 'circuit_name']} ({agg3['avg_speed'].max():.1f} km/h); slowest: {agg3.loc[agg3['avg_speed'].idxmin(), 'circuit_name']} ({agg3['avg_speed'].min():.1f} km/h)."))
            sp = allc.pivot_table(index="circuit_name", columns="season_year", values="average_speed_kmh",
                                  aggfunc=lambda x: x[x > 0].mean())
            if sp.shape[0] >= 2 and sp.shape[1] >= 2:
                st.subheader("🏔️ 3D Speed Surface — Circuit × Season")
                sf = go.Figure(go.Surface(z=sp.values, x=[int(c) for c in sp.columns], y=list(sp.index),
                                          colorscale="Turbo", colorbar=dict(title="km/h")))
                sf.update_layout(scene=dict(xaxis_title="Season", yaxis_title="Circuit", zaxis_title="Avg speed (km/h)"),
                                 title="Average race speed by circuit and season")
                if st.toggle("Show as a simple 2D heatmap (easier to read)", key="circuit_surface_2d"):
                    heat = px.imshow(sp, color_continuous_scale="Turbo", text_auto=".0f", aspect="auto",
                                     labels={"x": "Season", "y": "Circuit", "color": "km/h"},
                                     title="Average race speed by circuit and season")
                    standard_chart(heat, height=max(420, 28 * len(sp) + 120),
                                   insight="Same data as the 3D surface: each cell is the average race speed of one circuit in one season. Blank cells = the circuit was not on that season's calendar.")
                else:
                    standard_chart(sf, height=620, guide="circuit_speed_surface")
            anim = allc.groupby(["season_year", "circuit_name"], as_index=False).agg(
                avg_pos=("position", "mean"), entries=("position", "count"),
                avg_speed=("average_speed_kmh", lambda x: x[x > 0].mean())).dropna(subset=["avg_speed"])
            if anim["season_year"].nunique() > 1:
                st.subheader("🎞️ Animated Circuits by Season")
                af = px.scatter(anim.sort_values("season_year"), x="avg_speed", y="avg_pos", size="entries",
                                color="circuit_name", hover_name="circuit_name", animation_frame="season_year",
                                animation_group="circuit_name", size_max=42,
                                range_x=[anim["avg_speed"].min() * .97, anim["avg_speed"].max() * 1.03],
                                range_y=[anim["avg_pos"].max() * 1.05, max(anim["avg_pos"].min() * .9, 0)],
                                labels={"avg_speed": "Avg speed (km/h)", "avg_pos": "Avg position"})
                af.update_layout(showlegend=False)
                standard_chart(af, height=560, guide="circuit_animation")
            st.subheader("Circuit Performance Data")
            show_table(circuit_summary)
            add_download_csv(circuit_summary, "motogp_circuit_performance_2020_2026.csv")
        else:
            st.warning("No circuit records were found for the selected dataset.")
    else:
        st.warning("Circuit or season fields are unavailable in the Hive results.")

# =========================================================
# 07 TREND ANALYSIS
# =========================================================
elif page == "07. Trend Analysis":
    page_header("Historical Trend Analysis", "How total championship points moved from season to season.", "Insights & Prediction", ["Trends"])
    page_intro('How has the championship grown season by season?',
               'Follow the line and area charts, then the waterfall to see the change from one season to the next.')
    if {"season_year", "total_points"}.issubset(season_df.columns):
        trend = season_df.sort_values("season_year").copy()
        trend["points_change"] = trend["total_points"].diff()
        trend["points_change_pct"] = trend["total_points"].pct_change() * 100
        _best = trend.loc[trend["total_points"].idxmax()]
        _jump = trend.dropna(subset=["points_change"])
        kpi_tiles([("📅", "Seasons analysed", fmt(len(trend)), f"{int(trend['season_year'].min())} → {int(trend['season_year'].max())}"),
                   ("🔝", "Biggest season", str(int(_best["season_year"])), f"{fmt(_best['total_points'])} points"),
                   ("📈", "Biggest jump", str(int(_jump.loc[_jump["points_change"].idxmax(), "season_year"])) if not _jump.empty else "—",
                    f"+{fmt(_jump['points_change'].max())} points vs year before" if not _jump.empty else ""),
                   ("⚡", "Sprint era", "2023 →", "Sprint races add a 2nd result every weekend")], columns=4)
        st.subheader("Championship Points Trend")
        standard_chart(px.line(trend, x="season_year", y="total_points", markers=True), guide="trend_line")
        st.subheader("Area Chart — Season Points")
        standard_chart(px.area(trend, x="season_year", y="total_points"), guide="trend_area")
        st.subheader("Waterfall — Change in Season Points")
        waterfall = trend.dropna(subset=["points_change"])
        if not waterfall.empty:
            measures = ["relative"] * len(waterfall)
            fig = go.Figure(go.Waterfall(
                x=waterfall["season_year"].astype(str),
                y=waterfall["points_change"],
                measure=measures,
                text=waterfall["points_change"].round(0),
                connector={"line": {"color": "gray"}}
            ))
            standard_chart(fig, guide="trend_waterfall", insight=insight_text(lambda: f"Biggest increase: {int(waterfall.loc[waterfall['points_change'].idxmax(), 'season_year'])} (+{fmt(waterfall['points_change'].max())} points vs the previous season)."))
        try:
            render_trend_extra(valid_df)
        except Exception as error:
            friendly_error("Some extra charts could not be drawn",
                           "An additional chart hit an unexpected data format and was skipped.", error=error)
        show_table(trend)
        add_download_csv(trend, "motogp_season_trends.csv")
    else:
        st.warning("Season trend fields are unavailable.")

# =========================================================
# 08 RACE PREDICTION
# =========================================================
elif page == "08. Race Prediction":
    page_header("Top-10 Race Prediction",
                "The model estimates each rider's probability of finishing in the Top 10 from historical form. It is an estimate, not a guarantee.",
                "Insights & Prediction", ["Decision-tree model", "Single rider + full grid"])
    model_status_notice()
    if model is None:
        friendly_error(
            "The prediction model is not available right now",
            ("The saved model file could not be opened in this environment, and the automatic back-up training also did not succeed."
             if model_load_error is not None else
             "The model file (machine_learning/models/best_model.joblib) was not found, and the automatic back-up training did not succeed."),
            "All analytics pages (Home, Riders, Teams, Circuits, Latest Results, Live Timing) still work. "
            "To restore predictions, check that the model file exists and that requirements.txt pins the scikit-learn version used for training.",
            error=retrain_error or model_load_error, kind="error")
    elif not {"rider_name", "constructor_name", "team_name", "circuit_name", "season_year",
              "session_type", "session_date", "position", "points"}.issubset(valid_df.columns):
        missing = sorted({"rider_name", "constructor_name", "team_name", "circuit_name", "season_year",
                          "session_type", "session_date", "position", "points"} - set(valid_df.columns))
        friendly_error("Some data needed for prediction is missing",
                       "The prediction uses each rider's past results, but these columns are missing from the loaded data: "
                       + ", ".join(missing) + ".",
                       "Check that the processed CSV / Hive table is the full 2020–2026 results file.")
    else:
        riders = sorted(valid_df["rider_name"].dropna().unique())
        constructors = sorted(valid_df["constructor_name"].dropna().unique())
        teams = sorted(valid_df["team_name"].dropna().unique())
        circuits = sorted(valid_df["circuit_name"].dropna().unique())
        latest_season = int(valid_df["season_year"].max())
        sort_cols = [c for c in ["session_date", "event_id"] if c in valid_df.columns]

        def latest_value(rider, column):
            rows = valid_df[valid_df["rider_name"] == rider].sort_values(sort_cols)[column].dropna()
            return rows.iloc[-1] if len(rows) else None

        def default_index(options, value):
            return options.index(value) if value in options else 0

        def build_features(rider, session_type, season, constructor, team, circuit, race_date):
            hist = valid_df[(valid_df["rider_name"] == rider) & (valid_df["session_type"] == session_type)
                            & (valid_df["session_date"] < pd.Timestamp(race_date))]
            n = len(hist)
            return {
                "previous_position_mean": hist["position"].mean() if n else 0,
                "previous_points_mean": hist["points"].mean() if n else 0,
                "previous_top10_rate": hist["position"].le(10).mean() if n else 0,
                "previous_events_count": n,
                "has_previous_history": int(n > 0),
                "season_year": season, "session_type": session_type, "rider_name": rider,
                "constructor_name": constructor, "team_name": team, "circuit_name": circuit,
            }

        page_intro(
            "Will this rider finish in the Top 10 at this circuit?",
            "Pick a rider, session, season and circuit, then press Predict. The team list only shows teams the rider "
            "really raced for, and the constructor follows the team automatically. Turn on What-if mode to test a hypothetical transfer.")
        with st.expander("ℹ️ How does the prediction work? (simple explanation)"):
            st.markdown(
                "- The model is a **Decision Tree**: a set of yes/no questions learned from 2020–2026 results, "
                "e.g. *'Has this rider finished Top 10 in more than 60% of past races?'*\n"
                "- It looks at the rider's **past form for the chosen session type** (average finish, average points, "
                "Top-10 rate, number of earlier events) plus **season, team, constructor and circuit**.\n"
                "- Only results **before** the chosen race date are used, so the model never sees the future.\n"
                "- The output is a **probability** (0–100%). Above 50% means the model expects a Top-10 finish.\n"
                "- **Full Grid** runs the same rider-level prediction for every rider of the latest season, "
                "each with their **current** team and constructor."
            )
        tab_one, tab_grid = st.tabs(["🎯  Single Rider", "🏁  Full Grid"])

        with tab_one:
            # Valid rider–team pairings come from the rider's own race history, so a
            # rider can only be predicted for a team they actually rode for.
            # A clearly-labelled "what-if transfer" mode keeps the scenario feature.
            def rider_lineups(rider_name):
                hist = valid_df[valid_df["rider_name"] == rider_name].dropna(subset=["team_name"])
                if hist.empty:
                    return pd.DataFrame(columns=["team_name", "constructor_name", "first", "last"])
                hist = hist.sort_values(sort_cols)
                return (hist.groupby("team_name", as_index=False)
                        .agg(constructor_name=("constructor_name", "last"),
                             first=("season_year", "min"), last=("season_year", "max"))
                        .sort_values("last", ascending=False).reset_index(drop=True))

            def team_constructor(team_name):
                rows = valid_df[valid_df["team_name"] == team_name].sort_values(sort_cols)["constructor_name"].dropna()
                return rows.iloc[-1] if len(rows) else None

            x1, x2 = st.columns(2)
            with x1:
                rider = st.selectbox("Rider", riders, key="pred_rider")
                session_type = st.selectbox("Session Type", ["RAC", "SPR"], key="pred_session",
                                            help="RAC = full Grand Prix race, SPR = Saturday Sprint (half distance).")
                prediction_season = st.selectbox("Prediction Season", list(range(2026, 2031)), key="pred_season")
                circuit = st.selectbox("Circuit", circuits, key="pred_circuit")
            lineups = rider_lineups(rider)
            with x2:
                what_if = st.toggle("🔀 What-if mode: imagine a transfer to another team", key=f"pred_whatif_{rider}",
                                    help="Off = only the teams this rider has really raced for. "
                                         "On = any team, to test a hypothetical transfer.")
                if what_if or lineups.empty:
                    team_options = teams
                    default_team = latest_value(rider, "team_name")
                else:
                    team_options = lineups["team_name"].tolist()
                    default_team = team_options[0]
                team = st.selectbox("Team" + (" (any team — hypothetical)" if what_if else " (rider's own teams)"),
                                    team_options, key=f"pred_team_{rider}_{what_if}",
                                    index=default_index(team_options, default_team))
                if not what_if and not lineups.empty:
                    constructor = lineups.loc[lineups["team_name"] == team, "constructor_name"].iloc[0]
                else:
                    constructor = team_constructor(team) or latest_value(rider, "constructor_name")
                st.text_input("Constructor (set automatically from the team)", value=str(constructor),
                              disabled=True, key=f"pred_con_view_{rider}_{team}")
                if not lineups.empty:
                    st.caption("Team history: " + " · ".join(
                        f"{r.team_name} ({int(r.first)}" + (f"–{int(r.last)})" if r.last != r.first else ")")
                        for r in lineups.itertuples()))
            if what_if and team not in lineups["team_name"].tolist():
                friendly_error(
                    "Hypothetical scenario",
                    f"{rider} has never raced for {team}. The result below answers the question "
                    f"\"what if {rider} moved to {team}?\" — it is a simulation, not a real line-up.",
                    kind="info")
            race_date = st.date_input("Expected Race Date", value=pd.Timestamp.today().date(), key="pred_date",
                                      help="Only results BEFORE this date are used as the rider's history, so the model never 'sees the future'.")
            if st.button("Predict Top-10 Outcome", type="primary", key="predict_single"):
                feats = build_features(rider, session_type, prediction_season, constructor, team, circuit, race_date)
                input_data = pd.DataFrame([feats])
                try:
                    probability = float(model.predict_proba(input_data)[0][1])
                    prediction = int(model.predict(input_data)[0])
                except Exception as error:
                    friendly_error(
                        "The model could not make this prediction",
                        "The model received the inputs but could not calculate a result. This usually happens when the saved "
                        "model was trained with different input columns than the ones the dashboard sends.",
                        "Try another rider or circuit. If it keeps happening, re-train and re-save the model with the "
                        "training notebook so its inputs match the dashboard.",
                        error=error, kind="error")
                else:
                    st.divider()
                    verdict, css = ("Top-10 finish likely", "yes") if prediction == 1 else ("Outside the Top-10", "no")
                    scenario = " · what-if transfer" if what_if and team not in lineups["team_name"].tolist() else ""
                    st.markdown(
                        f'<div class="mg-result {css}"><div class="mg-kicker">Model verdict</div>'
                        f'<div class="mg-result-main">{verdict}</div>'
                        f'<div class="mg-sub">{html.escape(rider)} · {html.escape(str(team))} ({html.escape(str(constructor))}) · '
                        f'{html.escape(circuit)} · {session_type} {prediction_season}{scenario}</div></div>',
                        unsafe_allow_html=True)
                    m1, m2, m3, m4 = st.columns(4)
                    m1.metric("Top-10 Probability", f"{probability * 100:.1f}%")
                    m2.metric("Previous Events", fmt(feats["previous_events_count"]))
                    m3.metric("Historical Top-10 Rate", f"{feats['previous_top10_rate'] * 100:.1f}%")
                    m4.metric("Avg Previous Finish", f"P{feats['previous_position_mean']:.1f}" if feats["previous_events_count"] else "N/A")
                    if feats["previous_events_count"] == 0:
                        friendly_error(
                            "No race history for this rider yet",
                            "This rider has no earlier results for this session type before the chosen date, "
                            "so the estimate relies only on team, constructor and circuit.",
                            "Treat this probability with extra caution.", kind="info")
                    # Plain-language reasons
                    rate = feats["previous_top10_rate"] * 100
                    reasons = []
                    if feats["previous_events_count"]:
                        reasons.append(f"finished in the Top 10 in {rate:.0f}% of {feats['previous_events_count']} earlier "
                                       f"{'races' if session_type == 'RAC' else 'sprints'}")
                        reasons.append(f"average finishing position so far is P{feats['previous_position_mean']:.1f}")
                    reasons.append(f"rides for {team} on a {constructor}")
                    st.markdown(
                        f'<div class="mg-guide"><div><span class="mg-guide-tag insight">💡 Why this result</span>'
                        f'{html.escape(rider)} {html.escape("; ".join(reasons))}. The model combines these facts with the circuit '
                        f'and season to estimate a {probability * 100:.0f}% chance of a Top-10 finish.</div></div>',
                        unsafe_allow_html=True)
                    gauge = go.Figure(go.Indicator(
                        mode="gauge+number", value=probability * 100, number={"suffix": "%"},
                        title={"text": "Estimated Top-10 Probability"},
                        gauge={"axis": {"range": [0, 100]}, "bar": {"color": "#ffffff", "thickness": .22},
                               "steps": [{"range": [0, 40], "color": "#7a1a2b"},
                                         {"range": [40, 60], "color": "#a8731f"},
                                         {"range": [60, 100], "color": "#1f7a5a"}],
                               "threshold": {"line": {"color": "#fff", "width": 3}, "value": 50}}))
                    standard_chart(gauge, height=330, guide="pred_gauge")
                    st.caption("Probability is a model estimate, not a guarantee or betting advice.")

        with tab_grid:
            st.markdown(f"Rank **every rider seen in {latest_season}** by Top-10 probability, using each rider's latest team and constructor.")
            g1, g2, g3, g4 = st.columns(4)
            grid_circuit = g1.selectbox("Circuit", circuits, key="grid_circuit")
            grid_session = g2.selectbox("Session", ["RAC", "SPR"], key="grid_session")
            grid_season = g3.selectbox("Season", list(range(2026, 2031)), key="grid_season")
            grid_date = g4.date_input("Race date", value=pd.Timestamp.today().date(), key="grid_date")
            if st.button("Predict full grid", type="primary", key="predict_grid"):
                grid_riders = sorted(valid_df.loc[valid_df["season_year"] == latest_season, "rider_name"].dropna().unique())
                rows = []
                for r in grid_riders:
                    con, tm = latest_value(r, "constructor_name"), latest_value(r, "team_name")
                    if con is None or tm is None:
                        continue
                    rows.append(build_features(r, grid_session, grid_season, con, tm, grid_circuit, grid_date))
                if not rows:
                    st.info("No riders available to predict.")
                else:
                    grid_in = pd.DataFrame(rows)
                    try:
                        grid_in["Top-10 probability (%)"] = (model.predict_proba(grid_in)[:, 1] * 100).round(1)
                    except Exception as error:
                        friendly_error(
                            "The full-grid prediction could not be calculated",
                            "The model could not process the inputs for the whole grid. This usually means the saved model "
                            "expects different input columns than the ones the dashboard sends.",
                            "Try the Single Rider tab, or re-train and re-save the model so its inputs match the dashboard.",
                            error=error, kind="error")
                    else:
                        out = grid_in[["rider_name", "team_name", "constructor_name", "previous_events_count",
                                       "previous_top10_rate", "Top-10 probability (%)"]].rename(columns={
                            "rider_name": "Rider", "team_name": "Team", "constructor_name": "Constructor",
                            "previous_events_count": "Past events", "previous_top10_rate": "Past Top-10 rate"})
                        out["Past Top-10 rate"] = (out["Past Top-10 rate"] * 100).round(1)
                        out = out.sort_values("Top-10 probability (%)", ascending=False).reset_index(drop=True)
                        out.insert(0, "Rank", out.index + 1)
                        fig = px.bar(out.sort_values("Top-10 probability (%)"), x="Top-10 probability (%)", y="Rider",
                                     orientation="h", color="Top-10 probability (%)", range_color=[0, 100],
                                     color_continuous_scale=["#7a1a2b", "#e32645", "#ffb347", "#2ecc8f"],
                                     text="Top-10 probability (%)", hover_data=["Team", "Constructor"],
                                     title=f"{grid_circuit} · {grid_session} {grid_season}")
                        fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside", cliponaxis=False)
                        fig.add_vline(x=50, line_dash="dash", line_color="rgba(255,255,255,.5)")
                        fig.update_xaxes(range=[0, 108])
                        fig.update_layout(coloraxis_showscale=False)
                        standard_chart(fig, height=max(380, 30 * len(out) + 120), guide="pred_grid")
                        show_table(out)
                        add_download_csv(out, "motogp_grid_prediction.csv", "Download grid prediction")
                        st.caption("Probability is a model estimate, not a guarantee or betting advice.")

# =========================================================
# 09 MACHINE LEARNING
# =========================================================
elif page == "09. Machine Learning":
    page_header("Machine Learning", "How the Top-10 predictor was built, what it looks at, and which signals matter most.",
                "Insights & Prediction", ["Target: top_10", "CRISP-DM"])
    page_intro('How was the prediction model built, and what does it look at?',
               'See which inputs the model relies on most, then the six CRISP-DM steps followed in this project.')
    _est = (list(model.named_steps.values())[-1] if hasattr(model, "named_steps") else model) if model is not None else None
    kpi_tiles([("🎯", "Target variable", "top_10", "finish in the Top 10? yes / no"),
               ("🧪", "Algorithms compared", "4", "LogReg · Tree · Forest · XGBoost"),
               ("🌳", "Deployed model", type(_est).__name__ if _est is not None else "Not loaded",
                {"saved": "saved model file", "retrained": "auto-retrained"}.get(model_source, ""))], columns=3)
    st.caption("Algorithms compared: Logistic Regression, Decision Tree, Random Forest and XGBoost.")
    model_status_notice()
    if model_source == "retrained" and retrain_metrics:
        st.subheader(f"Retrained model — hold-out test on season {retrain_metrics['Test season']}")
        rm = st.columns(5)
        for col, name in zip(rm, ["Accuracy", "Precision", "Recall", "F1-score", "ROC-AUC"]):
            col.metric(name, f"{retrain_metrics[name] * 100:.2f}%")
        st.caption("These scores belong to the auto-retrained model. The Model Evaluation page shows the recorded results of the original model.")

    def feature_names_for(m, n):
        """Readable names from the pipeline's preprocessor, if it exposes them."""
        try:
            if hasattr(m, "named_steps"):
                pre = list(m.named_steps.values())[0]
                if hasattr(pre, "get_feature_names_out"):
                    names = [str(x).split("__", 1)[-1] for x in pre.get_feature_names_out()]
                    if len(names) == n:
                        return names
        except Exception:
            pass
        return None

    if model is not None:
        try:
            estimator = list(model.named_steps.values())[-1] if hasattr(model, "named_steps") else model
            if hasattr(estimator, "feature_importances_"):
                importances = np.asarray(estimator.feature_importances_)
                names = feature_names_for(model, len(importances))
                if names is None:
                    raw_names = getattr(estimator, "feature_names_in_", None)
                    names = list(raw_names) if raw_names is not None and len(raw_names) == len(importances) \
                        else [f"Feature {i + 1}" for i in range(len(importances))]
                fi = pd.DataFrame({"Feature": names, "Importance": importances})
                source_cols = ["session_type", "rider_name", "constructor_name", "team_name", "circuit_name"]
                fi["Input"] = fi["Feature"].apply(
                    lambda f: next((c for c in source_cols if str(f).startswith(c + "_")), f))
                left, right = st.columns(2)
                with left:
                    st.subheader("Importance by input")
                    grouped = fi.groupby("Input", as_index=False)["Importance"].sum().sort_values("Importance")
                    standard_chart(px.bar(grouped, x="Importance", y="Input", orientation="h",
                                          color="Importance", color_continuous_scale=["#2a1822", "#e32645", "#ffd23f"]), height=420, guide="ml_importance_input")
                with right:
                    st.subheader("Top individual features")
                    top_fi = fi.sort_values("Importance", ascending=False).head(15).sort_values("Importance")
                    standard_chart(px.bar(top_fi, x="Importance", y="Feature", orientation="h",
                                          color="Importance", color_continuous_scale=["#2a1822", "#e32645", "#ffd23f"]), height=420, guide="ml_importance_feature")
                with st.expander("Full feature-importance table"):
                    show_table(fi.sort_values("Importance", ascending=False)[["Feature", "Input", "Importance"]])
            else:
                st.info("The loaded estimator does not expose native feature_importances_.")
        except Exception as error:
            st.warning("Feature importance could not be displayed for this model. Other pages are unaffected.")
            st.caption(f"{type(error).__name__}: {error}")
        with st.expander("Model file"):
            st.code(str(MODEL_PATH))
    elif model_load_error is not None:
        st.warning("Saved model could not be loaded in this environment (often a scikit-learn / xgboost version mismatch). "
                   "The workflow below and all analytics pages remain available.")
        st.caption(f"Model loading detail: {type(model_load_error).__name__}: {model_load_error}")
        if retrain_error is not None:
            st.caption(f"Retraining detail: {type(retrain_error).__name__}: {retrain_error}")
    else:
        st.warning(f"Model file is not available: {MODEL_PATH}")

    st.subheader("Model development workflow")
    phases = [
        ("1 · Business Understanding", "Define the MotoGP race-outcome prediction problem."),
        ("2 · Data Understanding", "Explore MotoGP records from 2020–2026."),
        ("3 · Data Preparation", "Clean data and engineer historical rider features."),
        ("4 · Modelling", "Train Logistic Regression, Decision Tree, Random Forest and XGBoost."),
        ("5 · Evaluation", "Accuracy, Precision, Recall, F1-score and ROC-AUC."),
        ("6 · Deployment", "Present analytics and predictions through Streamlit."),
    ]
    st.markdown('<div class="mg-steps">' + "".join(
        f'<div class="mg-step"><b>{html.escape(t)}</b><span>{html.escape(d)}</span></div>' for t, d in phases) + '</div>',
        unsafe_allow_html=True)

# =========================================================
# 10 MODEL EVALUATION
# =========================================================
elif page == "10. Model Evaluation":
    page_header("Model Evaluation", "Validation comparison of four classifiers and the separate 2026 hold-out test for the deployed model.", "Insights & Prediction", ["Top-10 classification", "Validation vs test"])
    page_intro('How accurate is the prediction model, and why was the Decision Tree chosen?',
               'Compare the four algorithms first, then the final test on unseen 2026 data. Open the metric guide if the terms are new.')

    # Previously recorded validation metrics from the project's model evaluation.
    # Keep the split label visible so validation scores are not confused with test scores.
    validation_metrics = pd.DataFrame([
        {"Model": "Logistic Regression", "Accuracy": 0.665829, "Precision": 0.726562, "Recall": 0.634091, "F1-score": 0.677184, "ROC-AUC": 0.768654},
        {"Model": "Decision Tree", "Accuracy": 0.727387, "Precision": 0.750562, "Recall": 0.759091, "F1-score": 0.754802, "ROC-AUC": 0.752330},
        {"Model": "Random Forest", "Accuracy": 0.706030, "Precision": 0.757500, "Recall": 0.688636, "F1-score": 0.721429, "ROC-AUC": 0.748793},
        {"Model": "XGBoost", "Accuracy": 0.712312, "Precision": 0.763092, "Recall": 0.695455, "F1-score": 0.727705, "ROC-AUC": 0.749103},
    ])
    test_metrics = pd.DataFrame([{
        "Metric": "Accuracy", "Score": 0.6791
    }, {
        "Metric": "Precision", "Score": 0.7006
    }, {
        "Metric": "Recall", "Score": 0.7294
    }, {
        "Metric": "F1-score", "Score": 0.7147
    }, {
        "Metric": "ROC-AUC", "Score": 0.7166
    }])

    with st.expander("📘 What do these metrics mean? (plain-language guide)", expanded=False):
        st.markdown(
            "The model answers one yes/no question: **will this rider finish in the Top 10?**\n\n"
            "| Metric | Simple meaning | MotoGP example |\n|---|---|---|\n"
            "| **Accuracy** | % of all predictions that were correct | Out of 100 predicted results, how many were right |\n"
            "| **Precision** | When the model says *Top 10*, how often is it right? | Says 10 riders will be Top 10 → 7 really are = 70% |\n"
            "| **Recall** | Of the riders who really finished Top 10, how many did the model catch? | 10 riders finished Top 10 → model predicted 7 of them = 70% |\n"
            "| **F1-score** | One number that balances Precision and Recall | High only if the model is both careful and complete |\n"
            "| **ROC-AUC** | How well the model ranks likely vs unlikely riders (0.5 = guessing, 1.0 = perfect) | 0.72 = clearly better than guessing |\n\n"
            "**Validation** data was used to choose the best algorithm; **test** data (2026) was kept hidden until the end "
            "to check the final model fairly — like a mock exam vs the real exam."
        )

    st.subheader("📊 Validation Performance — Model Comparison")
    st.caption("Recorded validation results. Scores are shown as percentages; higher is better.")
    metric_long = validation_metrics.melt(
        id_vars="Model", var_name="Evaluation Metric", value_name="Score"
    )
    metric_long["Score (%)"] = metric_long["Score"] * 100
    fig = px.bar(
        metric_long, x="Evaluation Metric", y="Score (%)", color="Model",
        barmode="group", text=metric_long["Score (%)"].round(1),
        title="Validation Metrics by Algorithm",
        hover_data={"Score (%)": ":.2f", "Score": False}
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_yaxes(range=[0, 100], ticksuffix="%")
    standard_chart(fig, height=480, guide="eval_validation")

    st.subheader("🏆 2026 Hold-out Test — Decision Tree")
    st.caption("Test results for the 2026 test split; kept separate from the validation comparison above.")
    m1, m2, m3, m4, m5 = st.columns(5)
    for col, (_, row) in zip([m1, m2, m3, m4, m5], test_metrics.iterrows()):
        col.metric(row["Metric"], f"{row['Score'] * 100:.2f}%")
    test_plot = test_metrics.copy()
    test_plot["Score (%)"] = test_plot["Score"] * 100
    test_fig = px.bar(
        test_plot.sort_values("Score (%)"), x="Score (%)", y="Metric",
        orientation="h", text=test_plot.sort_values("Score (%)")["Score (%)"].round(2),
        title="Decision Tree — 2026 Test Metrics"
    )
    test_fig.update_traces(texttemplate="%{text:.2f}%", textposition="outside", cliponaxis=False)
    test_fig.update_xaxes(range=[0, 100], ticksuffix="%")
    standard_chart(test_fig, height=390, guide="eval_test")

    st.subheader("Detailed Validation Results")
    validation_display = validation_metrics.copy()
    for metric in ["Accuracy", "Precision", "Recall", "F1-score", "ROC-AUC"]:
        validation_display[metric] = (validation_display[metric] * 100).round(2)
    show_table(validation_display)
    add_download_csv(validation_metrics, "motogp_validation_model_metrics.csv")

    st.info(
        "Interpretation: Decision Tree achieved the highest validation accuracy and F1-score "
        "among the four compared models in this recorded run. On the separate 2026 test split, "
        "its accuracy was 67.91% and F1-score was 71.47%. These metrics describe model performance; "
        "they do not guarantee actual race outcomes."
    )

    with st.expander("Saved model will not load? (scikit-learn version)"):
        try:
            import sklearn
            _sk = sklearn.__version__
        except Exception:
            _sk = "not installed"
        st.markdown(
            f"scikit-learn in this environment: **{_sk}**. A Decision Tree saved with scikit-learn 1.9 or older "
            "fails in 1.10+ with `TypeError: __cinit__() takes exactly 4 positional arguments (3 given)`. "
            "Fix: in requirements.txt pin the version used for training, e.g. `scikit-learn==1.9.0` "
            "(check with `pip show scikit-learn` in the training environment), or re-run the training notebook "
            "and save best_model.joblib again with the current version. Until then the dashboard retrains "
            "a Decision Tree automatically so predictions keep working."
        )

    st.subheader("Confusion Matrix and ROC Curve")
    prediction_file_candidates = [
        PROJECT_ROOT / "machine_learning" / "model_results" / "test_predictions.csv",
        PROJECT_ROOT / "machine_learning" / "modeling_results" / "test_predictions.csv",
        PROJECT_ROOT / "api_data" / "modeling_results" / "test_predictions.csv",
        PROJECT_ROOT / "machine_learning" / "test_predictions.csv",
    ]
    prediction_file = next((p for p in prediction_file_candidates if p.exists()), None)
    try:
        pred = pd.read_csv(prediction_file) if prediction_file else None
    except Exception as error:
        st.warning(f"Prediction file could not be read: {error}")
        pred, prediction_file = None, None
    if prediction_file:
        target_col = next((c for c in ["actual", "y_true", "top_10", "actual_top_10"] if c in pred.columns), None)
        predicted_col = next((c for c in ["predicted", "y_pred", "prediction", "predicted_top_10"] if c in pred.columns), None)
        probability_col = next((c for c in ["probability", "probability_top10", "top_10_probability", "y_score"] if c in pred.columns), None)
        if target_col and predicted_col:
            # Plain pandas crosstab: no sklearn import needed for this page.
            cm = (pd.crosstab(pd.to_numeric(pred[target_col], errors="coerce"),
                              pd.to_numeric(pred[predicted_col], errors="coerce"))
                  .reindex(index=[0, 1], columns=[0, 1], fill_value=0).values)
            fig = px.imshow(cm, text_auto=True, x=["Predicted Not Top-10", "Predicted Top-10"],
                            y=["Actual Not Top-10", "Actual Top-10"],
                            color_continuous_scale="Reds", title="Confusion Matrix")
            standard_chart(fig, guide="eval_confusion")
        else:
            st.warning("Prediction file found, but actual/predicted column names were not recognized.")
        roc_ready = False
        if target_col and probability_col:
            try:
                from sklearn.metrics import roc_curve, auc
                fpr, tpr, _ = roc_curve(pred[target_col], pred[probability_col])
                roc_auc = auc(fpr, tpr)
                roc_ready = True
            except Exception as error:
                st.caption(f"ROC curve could not be computed: {type(error).__name__}: {error}")
        if roc_ready:
            roc_df = pd.DataFrame({"False Positive Rate": fpr, "True Positive Rate": tpr})
            fig = px.line(roc_df, x="False Positive Rate", y="True Positive Rate",
                          title=f"ROC Curve (AUC = {roc_auc:.3f})")
            fig.add_shape(type="line", x0=0, y0=0, x1=1, y1=1,
                          line=dict(dash="dash", color="gray"))
            standard_chart(fig, guide="eval_roc")
        elif not (target_col and probability_col):
            st.caption("ROC curve needs a probability/score column in the prediction file.")
    else:
        st.caption(
            "A confusion matrix and ROC curve are not shown because a test_predictions.csv "
            "file with actual labels, predicted labels and prediction probabilities was not found. "
            "The charts above use the recorded evaluation metrics instead."
        )

# =========================================================
# 11 LATEST RESULTS (2026)
# =========================================================
elif page == "11. Latest Results (2026)":
    page_header("Latest Results — 2026", "Completed Sprint and Grand Prix classifications from the latest-results dataset.", "Insights & Prediction", ["2026 season"])
    page_intro('What are the newest 2026 Sprint and Grand Prix results?',
               'Use the filters to choose a Grand Prix and session; the table and charts update automatically.')
    st.info(
        "This dataset is separate from the historical 2020–2026 table. The API extract has no points column, "
        "so the standings below apply the official MotoGP points scale to every classified position."
    )
    with st.spinner("Loading Latest Results..."):
        latest_data = get_latest_data()
    render_latest_results(latest_data, key_prefix="latest")


# =========================================================
# FOOTER
# =========================================================
st.divider()
st.caption(
    "MotoGP Predictive Analytics | Race Analytics | "
    "Python | Streamlit | Plotly | Scikit-learn | CRISP-DM"
)
