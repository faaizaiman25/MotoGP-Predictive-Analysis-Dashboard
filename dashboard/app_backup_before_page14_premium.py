import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import joblib
import unicodedata
import re
import json
import requests
from pathlib import Path
import sys
from datetime import datetime

# =========================================================
# PROJECT CONFIGURATION
# =========================================================
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from etl.hive_connector import HiveConnector

st.set_page_config(
    page_title="MotoGP Predictive Analytics",
    page_icon="🏁",
    layout="wide",
    initial_sidebar_state="expanded"
)

CSS_PATH = PROJECT_ROOT / "dashboard" / "assets" / "style.css"
if CSS_PATH.exists():
    with open(CSS_PATH, "r", encoding="utf-8-sig") as css_file:
        st.markdown(f"<style>{css_file.read()}</style>", unsafe_allow_html=True)


# Premium MotoGP sidebar styling
st.markdown("""
<style>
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
    margin-top: 6px;
    font-size: .76rem;
    color: #aeb0bd;
}
[data-testid="stSidebar"] .nav-section {
    margin: 20px 0 8px;
    padding: 7px 10px;
    border-left: 3px solid #e32645;
    border-radius: 0 8px 8px 0;
    background: rgba(255,255,255,.045);
    color: #f4f4f7;
    font-size: .78rem;
    font-weight: 800;
    letter-spacing: .45px;
    text-transform: uppercase;
}
[data-testid="stSidebar"] div.stButton > button {
    min-height: 42px;
    margin: 3px 0;
    padding: 8px 12px;
    border-radius: 10px;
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
</style>
""", unsafe_allow_html=True)


# Premium MotoGP sidebar styling
st.markdown("""
<style>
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
    margin-top: 6px;
    font-size: .76rem;
    color: #aeb0bd;
}
[data-testid="stSidebar"] .nav-section {
    margin: 20px 0 8px;
    padding: 7px 10px;
    border-left: 3px solid #e32645;
    border-radius: 0 8px 8px 0;
    background: rgba(255,255,255,.045);
    color: #f4f4f7;
    font-size: .78rem;
    font-weight: 800;
    letter-spacing: .45px;
    text-transform: uppercase;
}
[data-testid="stSidebar"] div.stButton > button {
    min-height: 42px;
    margin: 3px 0;
    padding: 8px 12px;
    border-radius: 10px;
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
</style>
""", unsafe_allow_html=True)

MODEL_PATH = PROJECT_ROOT / "machine_learning" / "models" / "best_model.joblib"
EXCLUDED_SESSION_IDS = [
    "ee5f8b4a-0910-469d-98f0-19b3769cd6d2",
    "c95eb694-faee-43ce-a5f0-7142acf8685e",
    "58452c1f-d739-49be-a3aa-046010b64ff1",
]

PAGES = {
    "A. MotoGP Performance & Race Analysis": [
        "01. Home Dashboard",
        "02. Individual Rider Analysis",
        "03. Team Analysis",
        "04. Constructor Analysis",
        "05. Race Results",
        "06. Circuit Analysis",
    ],
    "B. Data Engineering & Analytics": [
        "07. Big Data Processing",
        "08. Data Warehouse",
        "09. Trend Analysis",
    ],
    "C. Machine Learning": [
        "10. Race Prediction",
        "11. Machine Learning",
        "12. Model Evaluation",
        "13. Latest Results (2026)",
    ],
    "D. Live Race Monitoring": [
        "14. MotoGP Live Timing",
    ],
}

# =========================================================
# DATA ACCESS
# =========================================================
@st.cache_data(ttl=300, show_spinner=False)
def load_hive_view(view_name):
    connector = HiveConnector()
    df = connector.read_sql(f"SELECT * FROM motogp_dw.{view_name}")
    df.columns = [str(c).split(".")[-1] for c in df.columns]
    return df

@st.cache_data(ttl=300, show_spinner=False)
def load_hive_results():
    connector = HiveConnector()
    df = connector.get_results()
    df.columns = [str(c).split(".")[-1] for c in df.columns]
    return df

@st.cache_data(ttl=300, show_spinner=False)
def load_latest_results():
    connector = HiveConnector()
    df = connector.get_latest_results()
    df.columns = [str(c).split(".")[-1] for c in df.columns]
    return df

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
    connector = HiveConnector()
    df = connector.read_sql(f"SELECT * FROM motogp_dw.{view_name}")
    df.columns = [str(c).split(".")[-1] for c in df.columns]
    return df

@st.cache_data(ttl=30, show_spinner=False)
def load_live_timing():
    """Load the latest MotoGP Live Timing snapshot from Hive."""
    connector = HiveConnector()
    df = connector.get_live_timing()

    if df is None:
        return pd.DataFrame()

    return df

@st.cache_resource
def load_model():
    return joblib.load(MODEL_PATH)

def normalize_rider_name(name):
    name = unicodedata.normalize("NFKD", str(name))
    name = "".join(c for c in name if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", name.lower())

RIDER_IMAGE_DIR = PROJECT_ROOT / "dashboard" / "assets" / "riders"
RIDER_IMAGE_MAP = {
    normalize_rider_name(p.stem): p
    for p in RIDER_IMAGE_DIR.glob("*")
    if p.suffix.lower() in [".png", ".jpg", ".jpeg"]
} if RIDER_IMAGE_DIR.exists() else {}

def get_rider_image(name):
    return RIDER_IMAGE_MAP.get(normalize_rider_name(name))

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
        st.dataframe(df, use_container_width=True, hide_index=True)

def add_download_csv(df, filename, label="Download CSV"):
    if df is not None and not df.empty:
        st.download_button(
            label,
            data=df.to_csv(index=False).encode("utf-8-sig"),
            file_name=filename,
            mime="text/csv"
        )

def standard_chart(fig, height=430):
    fig.update_layout(
        height=height,
        margin=dict(l=20, r=20, t=65, b=20),
        legend_title_text=""
    )
    st.plotly_chart(fig, use_container_width=True)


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
    local_dir = PROJECT_ROOT / "dashboard" / "assets" / "circuits"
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
    search_names = aliases.get(name.lower(), [name])
    if name not in search_names:
        search_names.append(name)

    def wikipedia_photo(title):
        # Try multiple article-title candidates because dataset names vary.
        for candidate in search_names:
            try:
                url = "https://en.wikipedia.org/api/rest_v1/page/summary/" + quote(candidate.replace(" ", "_"))
                response = requests.get(url, headers=headers, timeout=8)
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
                                    headers=headers, timeout=10)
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
st.title("🏁 MotoGP Predictive Analytics Dashboard")
st.caption("Sports Performance Analysis & Race Outcome Prediction | 2020–2026")

try:
    with st.spinner("Connecting to MotoGP Hive Data Warehouse..."):
        season_df = load_hive_view("vw_season_performance")
        rider_df = load_hive_view("vw_rider_performance")
        constructor_df = load_hive_view("vw_constructor_performance")
        team_df = load_hive_view("vw_team_performance")
        circuit_df = load_hive_view("vw_circuit_performance")
        session_df = load_hive_view("vw_session_performance")
        raw_df = load_hive_results()
    model = load_model() if MODEL_PATH.exists() else None
except Exception as error:
    st.error("Unable to load Hive data or the Machine Learning model.")
    st.exception(error)
    st.stop()

# =========================================================
# DATA PREPARATION
# =========================================================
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

# Normalize numeric fields in Hive aggregate views where available.
for frame in [season_df, rider_df, constructor_df, team_df, circuit_df, session_df]:
    for col in frame.columns:
        if col in ["season_year", "total_points", "total_entries", "total_riders",
                   "podium_finishes", "average_position"]:
            frame[col] = pd.to_numeric(frame[col], errors="coerce")

# =========================================================
# GLOBAL FILTERS / SIDEBAR
# =========================================================
st.sidebar.markdown(
    """
    <div class="motogp-brand">
        <div class="motogp-brand-title">🏍️ MotoGP<br>Analytics Hub</div>
        <div class="motogp-brand-sub">PERFORMANCE • DATA • PREDICTION</div>
    </div>
    """,
    unsafe_allow_html=True
)

all_pages = [item for group_pages in PAGES.values() for item in group_pages]
if "current_dashboard_page" not in st.session_state:
    st.session_state["current_dashboard_page"] = "01. Home Dashboard"

for section, section_pages in PAGES.items():
    st.sidebar.markdown(
        f'<div class="nav-section">{section}</div>',
        unsafe_allow_html=True
    )
    for index, page_name in enumerate(section_pages):
        page_number = page_name[:2].replace(".", "")
        if st.sidebar.button(
            page_name,
            key=f"nav_page_{page_number}",
            type="primary" if st.session_state["current_dashboard_page"] == page_name else "secondary",
            use_container_width=True
        ):
            st.session_state["current_dashboard_page"] = page_name
            st.rerun()

page = st.session_state["current_dashboard_page"]

# Load Live Timing only when its page is selected.
live_timing_df = pd.DataFrame()
if page == "14. MotoGP Live Timing":
    try:
        with st.spinner("Loading the latest MotoGP Live Timing snapshot from Hive..."):
            live_timing_df = load_live_timing()
    except Exception as error:
        st.error("Unable to load Live Timing data from Hive.")
        st.exception(error)


st.sidebar.markdown(
    f"""
    <div class="sidebar-status">
        <b>CONNECTED DATA</b><br>
        🟢 Apache Hive Data Warehouse<br>
        🧠 Decision Tree Model: {"Ready" if model is not None else "Not loaded"}<br>
        📊 {len(raw_df):,} historical records
    </div>
    """,
    unsafe_allow_html=True
)
if st.sidebar.button("↻ Refresh Hive Data", key="refresh_hive_data", use_container_width=True):
    st.cache_data.clear()
    st.rerun()


# Latest Results are loaded on demand, not during every dashboard startup.
# This prevents six additional Hive queries from delaying the 12 historical pages.
latest_pages = ["08. Data Warehouse", "13. Latest Results (2026)"]
if page in latest_pages:
    try:
        with st.spinner("Loading Latest Results from Hive..."):
            latest_raw_df = load_latest_results()
            latest_rider_df = load_latest_view("vw_latest_rider_performance")
            latest_team_df = load_latest_view("vw_latest_team_performance")
            latest_constructor_df = load_latest_view("vw_latest_constructor_performance")
            latest_event_df = load_latest_view("vw_latest_event_performance")
            latest_session_df = load_latest_view("vw_latest_session_performance")

        for col in ["season_year", "position", "rider_number", "total_laps", "top_speed"]:
            if col in latest_raw_df.columns:
                latest_raw_df[col] = pd.to_numeric(latest_raw_df[col], errors="coerce")

        if "session_date" in latest_raw_df.columns:
            latest_raw_df["session_date"] = pd.to_datetime(
                latest_raw_df["session_date"], errors="coerce"
            )

        valid_latest_df = latest_raw_df[
            latest_raw_df["session_type"].isin(["RAC", "SPR"])
        ].copy() if "session_type" in latest_raw_df.columns else latest_raw_df.copy()

    except Exception as error:
        st.error("Unable to load Latest Results from Hive.")
        st.exception(error)
        st.stop()

# =========================================================
# 01 HOME DASHBOARD
# =========================================================
if page == "01. Home Dashboard":
    st.header("Championship Overview")
    total_riders = raw_df["rider_name"].nunique() if "rider_name" in raw_df else 0
    total_events = raw_df["event_id"].nunique() if "event_id" in raw_df else 0
    total_points = metric_or_zero(valid_df, "points")
    total_podiums = int((valid_df["position"] <= 3).sum()) if "position" in valid_df else 0
    total_seasons = int(valid_df["season_year"].nunique()) if "season_year" in valid_df else 0

    k1, k2, k3, k4, k5, k6 = st.columns(6)
    k1.metric("Records", fmt(len(raw_df)))
    k2.metric("Riders", fmt(total_riders))
    k3.metric("Events", fmt(total_events))
    k4.metric("Seasons", fmt(total_seasons))
    k5.metric("Championship Points", fmt(total_points))
    k6.metric("Podium Finishes", fmt(total_podiums))

    st.divider()
    if "season_year" in season_df and "total_points" in season_df:
        left, right = st.columns(2)
        with left:
            st.subheader("Championship Points by Season")
            d = season_df.sort_values("season_year")
            standard_chart(px.bar(d, x="season_year", y="total_points", text="total_points",
                                  labels={"season_year": "Season", "total_points": "Points"}))
        with right:
            st.subheader("Race vs Sprint Distribution")
            if {"session_type", "total_entries"}.issubset(session_df.columns):
                standard_chart(px.pie(session_df, names="session_type", values="total_entries", hole=.55))
    st.subheader("Championship Points Trend — Area Chart")
    if {"season_year", "total_points"}.issubset(season_df.columns):
        standard_chart(px.area(season_df.sort_values("season_year"), x="season_year",
                               y="total_points", markers=True))
    st.subheader("Rider Performance — Bubble Chart")
    if {"rider_name", "total_points", "total_entries", "podium_finishes"}.issubset(rider_df.columns):
        bubbles = rider_df.groupby("rider_name", as_index=False).agg(
            total_points=("total_points", "sum"),
            total_entries=("total_entries", "sum"),
            podium_finishes=("podium_finishes", "sum")
        )
        standard_chart(px.scatter(
            bubbles, x="total_entries", y="total_points", size="podium_finishes",
            color="podium_finishes", hover_name="rider_name", size_max=42,
            labels={"total_entries": "Entries", "total_points": "Points",
                    "podium_finishes": "Podiums"}
        ))
    # Featured rider cards with local rider portraits (when available)
    st.divider()
    st.subheader("🏍️ Featured Riders — Championship Leaders")
    if {"rider_name", "total_points"}.issubset(rider_df.columns):
        home_top = rider_df.groupby("rider_name", as_index=False).agg(
            total_points=("total_points", "sum"),
            total_entries=("total_entries", "sum") if "total_entries" in rider_df.columns else ("total_points", "count"),
            podium_finishes=("podium_finishes", "sum") if "podium_finishes" in rider_df.columns else ("total_points", "count")
        ).sort_values("total_points", ascending=False).head(6)
        card_cols = st.columns(3)
        for idx, (_, rider_row) in enumerate(home_top.iterrows()):
            with card_cols[idx % 3]:
                with st.container(border=True):
                    rider_img = get_rider_image(rider_row["rider_name"])
                    if rider_img:
                        st.image(str(rider_img), use_container_width=True)
                    else:
                        st.markdown("<div style='height:150px;display:flex;align-items:center;justify-content:center;background:linear-gradient(135deg,#20232d,#11131a);border-radius:10px;font-size:3rem'>🏁</div>", unsafe_allow_html=True)
                    st.markdown(f"**{idx + 1}. {rider_row['rider_name']}**")
                    m1, m2 = st.columns(2)
                    m1.metric("Points", fmt(rider_row["total_points"]))
                    m2.metric("Podiums", fmt(rider_row["podium_finishes"]))

        st.subheader("Top 10 Riders — Championship Points")
        standard_chart(px.bar(
            home_top.sort_values("total_points"), x="total_points", y="rider_name",
            orientation="h", text="total_points", color="podium_finishes",
            hover_data=["total_entries"], labels={"total_points": "Championship Points", "rider_name": "Rider", "podium_finishes": "Podiums"}
        ))

    # Additional dashboard visualisations
    chart_left, chart_right = st.columns(2)
    with chart_left:
        st.subheader("🏆 Constructor Championship")
        if {"constructor_name", "total_points"}.issubset(constructor_df.columns):
            constructor_chart = constructor_df.groupby("constructor_name", as_index=False)["total_points"].sum().sort_values("total_points", ascending=False)
            standard_chart(px.bar(constructor_chart, x="constructor_name", y="total_points", color="total_points", text="total_points"))
        else:
            st.info("Constructor KPI data is unavailable.")
    with chart_right:
        st.subheader("🏁 Circuit Entries")
        if {"circuit_name", "total_entries"}.issubset(circuit_df.columns):
            circuit_chart = circuit_df.groupby("circuit_name", as_index=False)["total_entries"].sum().nlargest(10, "total_entries").sort_values("total_entries")
            standard_chart(px.bar(circuit_chart, x="total_entries", y="circuit_name", orientation="h", color="total_entries"))
        else:
            st.info("Circuit KPI data is unavailable.")

    st.subheader("📈 Season Performance Heatmap")
    if {"season_year", "total_points"}.issubset(season_df.columns):
        heat = season_df.sort_values("season_year")
        standard_chart(px.density_heatmap(heat, x="season_year", y="total_points", nbinsx=max(1, heat["season_year"].nunique()), title="Points Distribution Across Seasons"))

    st.subheader("⚡ Race vs Sprint — Session Comparison")
    if {"session_type", "total_entries"}.issubset(session_df.columns):
        standard_chart(px.pie(session_df, names="session_type", values="total_entries", hole=0.58,
                              title="Share of Race and Sprint Entries"))

# =========================================================
# 02 INDIVIDUAL RIDER ANALYSIS
# =========================================================
elif page == "02. Individual Rider Analysis":
    st.header("Individual Rider Analysis")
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
        avg_pos = metric_or_zero(profile.assign(
            weighted=profile["average_position"] * profile["total_entries"]
        ), "weighted") / entries if entries else np.nan
        img = get_rider_image(chosen)
        p1, p2 = st.columns([1, 3])
        with p1:
            if img:
                st.image(str(img), use_container_width=True)
        with p2:
            st.subheader(chosen)
            a, b, c, d = st.columns(4)
            a.metric("Points", fmt(points))
            b.metric("Entries", fmt(entries))
            c.metric("Podiums", fmt(podiums))
            d.metric("Avg Position", f"{avg_pos:.2f}" if pd.notna(avg_pos) else "N/A")

        if history.empty:
            st.info("No rider records for the selected filters.")
        else:
            by_season = history.groupby("season_year", as_index=False).agg(
                points=("points", "sum"),
                avg_position=("position", "mean"),
                wins=("position", lambda x: (x == 1).sum()),
                podiums=("position", lambda x: (x <= 3).sum())
            )
            st.subheader("Championship Points Trend")
            standard_chart(px.line(by_season, x="season_year", y="points", markers=True))
            st.subheader("Wins and Podiums by Season")
            standard_chart(px.bar(by_season, x="season_year", y=["wins", "podiums"], barmode="group"))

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
            standard_chart(fig)

            st.subheader("Finishing Position — Box and Whisker")
            standard_chart(px.box(history, x="session_type", y="position", color="session_type",
                                  points="all", labels={"position": "Finishing Position"}))
            st.subheader("Finishing Position Histogram")
            standard_chart(px.histogram(history, x="position", nbins=20,
                                         labels={"position": "Finishing Position"}))
            st.subheader("Average Speed by Season")
            speed = history[history["average_speed_kmh"] > 0].groupby("season_year", as_index=False).agg(
                average_speed=("average_speed_kmh", "mean")
            )
            if not speed.empty:
                standard_chart(px.line(speed, x="season_year", y="average_speed", markers=True))
            st.subheader("Circuit Performance")
            circuits = history.groupby("circuit_name", as_index=False).agg(
                points=("points", "sum"), avg_position=("position", "mean"),
                entries=("position", "count")
            ).sort_values("points", ascending=False).head(15)
            standard_chart(px.bar(circuits.sort_values("points"), x="points", y="circuit_name",
                                  orientation="h", hover_data=["avg_position", "entries"]))
            add_download_csv(history, f"{normalize_rider_name(chosen)}_rider_history.csv")
            show_table(by_season)

# =========================================================
# 03 TEAM ANALYSIS
# =========================================================
elif page == "03. Team Analysis":
    st.header("🏁 MotoGP Team Performance Centre")
    st.caption("Team profiles, rider portraits and season-by-season performance (2020–2026).")

    required_team_fields = {"team_name", "season_year", "rider_name", "points"}
    if required_team_fields.issubset(raw_df.columns):
        team_data = raw_df.copy()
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
            k1, k2, k3, k4 = st.columns(4)
            k1.metric("Teams", fmt(total_teams))
            k2.metric("Rider Entries", fmt(total_rider_entries))
            k3.metric("Championship Points", fmt(total_team_points))
            k4.metric("Seasons", fmt(display_data["season_year"].nunique()))

            st.subheader("📸 Team Gallery & Rider Line-up")
            st.caption("Team cards use rider portraits from dashboard/assets/riders when available. Rider-team membership is taken from the selected season's Hive records.")
            for row_start in range(0, min(len(team_summary), 12), 3):
                card_cols = st.columns(3)
                for col, (_, team_row) in zip(card_cols, team_summary.iloc[row_start:row_start + 3].iterrows()):
                    team_name = str(team_row["team_name"])
                    with col:
                        with st.container(border=True):
                            st.markdown(f"**{team_name}**")
                            team_riders = display_data[display_data["team_name"] == team_name]
                            rider_points = team_riders.groupby("rider_name", as_index=False)["points"].sum().sort_values("points", ascending=False)
                            image_riders = rider_points.head(2)
                            image_cols = st.columns(max(1, len(image_riders)))
                            shown_image = False
                            for image_col, (_, rider_row) in zip(image_cols, image_riders.iterrows()):
                                rider_name = str(rider_row["rider_name"])
                                rider_image = get_rider_image(rider_name)
                                with image_col:
                                    if rider_image:
                                        st.image(str(rider_image), caption=rider_name, use_container_width=True)
                                        shown_image = True
                                    else:
                                        st.markdown(
                                            "<div style='height:145px;display:flex;align-items:center;justify-content:center;"
                                            "background:linear-gradient(135deg,#242733,#11131a);border-radius:10px;font-size:2.5rem'>🏍️</div>",
                                            unsafe_allow_html=True
                                        )
                                        st.caption(rider_name)
                            if not shown_image:
                                st.caption("No local rider portrait found for this line-up.")
                            # Custom KPI cards avoid Streamlit's built-in metric
                            # ellipsis when large values are displayed in narrow columns.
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
                                    <div class="team-kpi-label">Riders</div>
                                    <div class="team-kpi-value">{fmt(team_row["riders"])}</div>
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
                color="total_points", text="total_points",
                labels={"total_points": "Championship Points", "team_name": "Team"},
                title=f"Team points — {selected_team_season}"
            ))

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
                st.plotly_chart(animated_fig, use_container_width=True)
                st.caption("Use the Play button on the chart to animate the season progression.")

            st.subheader("📈 Team Performance Trend")
            trend_data = season_team.copy()
            if not trend_data.empty:
                standard_chart(px.line(
                    trend_data, x="season_year", y="total_points", color="team_name",
                    markers=True, hover_data=["total_points"],
                    labels={"season_year": "Season", "total_points": "Points", "team_name": "Team"}
                ), height=480)

            left, right = st.columns(2)
            with left:
                st.subheader("Team Points Treemap")
                standard_chart(px.treemap(team_summary, path=["team_name"], values="total_points"))
            with right:
                st.subheader("Team Performance Bubble Chart")
                standard_chart(px.scatter(
                    team_summary, x="total_entries", y="total_points",
                    size="total_points", color="team_name", hover_name="team_name",
                    size_max=48, labels={"total_entries": "Rider Entries", "total_points": "Points"}
                ))

            st.subheader("Team Performance Data")
            show_table(team_summary)
            add_download_csv(display_data, "motogp_team_analysis_selected_season.csv")
    else:
        st.warning("Team analysis needs team_name, season_year, rider_name and points fields in the Hive results.")

# =========================================================
# 04 CONSTRUCTOR ANALYSIS
# =========================================================
elif page == "04. Constructor Analysis":
    st.header("Constructor Performance Analysis")
    if {"constructor_name", "total_points"}.issubset(constructor_df.columns):
        constructors = constructor_df.groupby("constructor_name", as_index=False).agg(
            total_points=("total_points", "sum"),
            total_entries=("total_entries", "sum") if "total_entries" in constructor_df else ("total_points", "count")
        ).sort_values("total_points", ascending=False)
        st.subheader("Constructor Championship Ranking")
        standard_chart(px.bar(constructors, x="constructor_name", y="total_points"))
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
        standard_chart(fig)
        show_table(constructors)
        add_download_csv(constructors, "motogp_constructor_analysis.csv")
    else:
        st.warning("Required constructor fields are not available.")

# =========================================================
# 05 RACE RESULTS
# =========================================================
elif page == "05. Race Results":
    st.header("Race Results Explorer")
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
    st.metric("Filtered Result Records", fmt(len(data)))
    if "session_date" in data and "points" in data:
        timeline = data.groupby("session_date", as_index=False).agg(points=("points", "sum")).dropna()
        st.subheader("Race Timeline")
        if not timeline.empty:
            standard_chart(px.line(timeline, x="session_date", y="points", markers=True))
    if {"session_type", "rider_name"}.issubset(data.columns):
        st.subheader("Session Type Distribution")
        counts = data["session_type"].value_counts().rename_axis("session_type").reset_index(name="records")
        standard_chart(px.pie(counts, names="session_type", values="records", hole=.45))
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
    st.header("🏁 MotoGP Circuit Gallery & Performance")
    st.caption("All circuits found in the Hive historical dataset are grouped by season (2020–2026). Real photos and track maps are retrieved from Wikipedia/Wikimedia Commons; missing images are clearly identified rather than replaced with invented pictures.")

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
            m1, m2, m3 = st.columns(3)
            m1.metric("Selected Season", str(selected_year))
            m2.metric("Circuits", f"{circuit_year_data['circuit_name'].nunique():,}")
            m3.metric("Race Records", f"{len(circuit_year_data):,}")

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
                                    st.image(photo_url, use_container_width=True, caption="Wikimedia Commons / Wikipedia")
                                else:
                                    st.info("Photo not found automatically. Use the direct image search below.")
                                    st.markdown(f"[Find real circuit photos on Wikimedia Commons](https://commons.wikimedia.org/w/index.php?search={requests.utils.quote(circuit_name + ' circuit')}&title=Special:MediaSearch&type=image)")
                            with image_cols[1]:
                                st.caption("Track layout")
                                if layout_url:
                                    st.image(layout_url, use_container_width=True, caption="Wikimedia Commons")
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
                                  title="Entries by Circuit and Season", color_continuous_scale="Turbo"), height=max(430, 28 * len(chart_data)))
            st.subheader("Circuit Performance Data")
            show_table(circuit_summary)
            add_download_csv(circuit_summary, "motogp_circuit_performance_2020_2026.csv")
        else:
            st.warning("No circuit records were found for the selected dataset.")
    else:
        st.warning("Circuit or season fields are unavailable in the Hive results.")

# =========================================================
# 07 BIG DATA PROCESSING
# =========================================================
elif page == "07. Big Data Processing":
    st.header("Big Data Processing & ETL Monitoring")
    st.markdown("**Project pipeline:** MotoGP API / Raw CSV → Python Extract → Transform → Hive Data Warehouse → Analytics Dashboard")
    stages = pd.DataFrame({
        "Stage": ["Extract", "Transform", "Load", "Analyze", "Visualize"],
        "Description": [
            "Collect MotoGP historical records",
            "Clean, normalize and prepare data",
            "Load transformed records into Hive",
            "Create Hive views and calculate KPIs",
            "Present interactive analytics in Streamlit"
        ],
        "Technology": ["Python / API", "Pandas / NumPy", "HDFS / Hive", "Hive SQL", "Streamlit / Plotly"]
    })
    st.subheader("ETL Workflow")
    standard_chart(px.funnel(stages, x=[len(raw_df)] * len(stages), y="Stage",
                             title="ETL and Analytics Stages"))
    st.subheader("Data Processing Summary")
    a, b, c = st.columns(3)
    a.metric("Raw Records", fmt(len(raw_df)))
    b.metric("Valid Position Records", fmt(len(valid_df)))
    c.metric("Removed / Invalid Rows", fmt(len(raw_df) - len(valid_df)))
    if "season_year" in raw_df:
        counts = raw_df.groupby("season_year").size().reset_index(name="records")
        standard_chart(px.bar(counts, x="season_year", y="records", title="Raw Records by Season"))
    st.subheader("Data Quality Checks")
    quality = pd.DataFrame({
        "Check": ["Missing rider name", "Missing event ID", "Missing finishing position",
                  "Duplicate full rows"],
        "Count": [
            int(raw_df["rider_name"].isna().sum()) if "rider_name" in raw_df else 0,
            int(raw_df["event_id"].isna().sum()) if "event_id" in raw_df else 0,
            int(raw_df["position"].isna().sum()) if "position" in raw_df else 0,
            int(raw_df.duplicated().sum())
        ]
    })
    show_table(quality)
    add_download_csv(quality, "motogp_data_quality_report.csv")

# =========================================================
# 08 DATA WAREHOUSE
# =========================================================
elif page == "08. Data Warehouse":
    st.header("Apache Hive Data Warehouse")
    st.caption("Dashboard data is retrieved through the HiveConnector and the motogp_dw database.")
    warehouse = pd.DataFrame({
        "Hive View": [
            "vw_season_performance", "vw_rider_performance",
            "vw_constructor_performance", "vw_team_performance",
            "vw_circuit_performance", "vw_session_performance", "motogp_results",
            "motogp_latest_results", "vw_latest_rider_performance",
            "vw_latest_team_performance", "vw_latest_constructor_performance",
            "vw_latest_event_performance", "vw_latest_session_performance"
        ],
        "Dashboard DataFrame": [
            "season_df", "rider_df", "constructor_df", "team_df",
            "circuit_df", "session_df", "raw_df", "latest_raw_df",
            "latest_rider_df", "latest_team_df", "latest_constructor_df",
            "latest_event_df", "latest_session_df"
        ],
        "Rows Retrieved": [
            len(season_df), len(rider_df), len(constructor_df), len(team_df),
            len(circuit_df), len(session_df), len(raw_df), len(latest_raw_df),
            len(latest_rider_df), len(latest_team_df), len(latest_constructor_df),
            len(latest_event_df), len(latest_session_df)
        ]
    })
    st.subheader("Warehouse View Inventory")
    show_table(warehouse)
    st.subheader("Raw Results Schema")
    schema = pd.DataFrame({
        "Column": raw_df.columns,
        "Data Type": [str(raw_df[c].dtype) for c in raw_df.columns],
        "Missing Values": [int(raw_df[c].isna().sum()) for c in raw_df.columns]
    })
    show_table(schema)
    st.subheader("Warehouse Data Preview")
    show_table(raw_df.head(100))
    add_download_csv(schema, "motogp_warehouse_schema.csv")

# =========================================================
# 09 TREND ANALYSIS
# =========================================================
elif page == "09. Trend Analysis":
    st.header("Historical Trend Analysis")
    if {"season_year", "total_points"}.issubset(season_df.columns):
        trend = season_df.sort_values("season_year").copy()
        trend["points_change"] = trend["total_points"].diff()
        trend["points_change_pct"] = trend["total_points"].pct_change() * 100
        st.subheader("Championship Points Trend")
        standard_chart(px.line(trend, x="season_year", y="total_points", markers=True))
        st.subheader("Area Chart — Season Points")
        standard_chart(px.area(trend, x="season_year", y="total_points"))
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
            standard_chart(fig)
        show_table(trend)
        add_download_csv(trend, "motogp_season_trends.csv")
    else:
        st.warning("Season trend fields are unavailable.")

# =========================================================
# 10 RACE PREDICTION
# =========================================================
elif page == "10. Race Prediction":
    st.header("🏆 MotoGP Top-10 Race Prediction")
    st.info("The model estimates Top-10 probability using historical rider performance. It does not guarantee a race result.")
    if model is None:
        st.error(f"Model file not found: {MODEL_PATH}")
    else:
        riders = sorted(valid_df["rider_name"].dropna().unique())
        constructors = sorted(valid_df["constructor_name"].dropna().unique())
        teams = sorted(valid_df["team_name"].dropna().unique())
        circuits = sorted(valid_df["circuit_name"].dropna().unique())
        x1, x2 = st.columns(2)
        with x1:
            rider = st.selectbox("Rider", riders)
            session_type = st.selectbox("Session Type", ["RAC", "SPR"])
            prediction_season = st.selectbox("Prediction Season", list(range(2026, 2031)))
        with x2:
            constructor = st.selectbox("Constructor", constructors)
            team = st.selectbox("Team", teams)
            circuit = st.selectbox("Circuit", circuits)
        race_date = st.date_input("Expected Race Date", value=pd.Timestamp.today().date())
        if st.button("Predict Top-10 Outcome", type="primary"):
            history = valid_df[
                (valid_df["rider_name"] == rider)
                & (valid_df["session_type"] == session_type)
                & (valid_df["session_date"] < pd.Timestamp(race_date))
            ].sort_values(["session_date", "event_id"]).copy()
            previous_position_mean = history["position"].mean() if len(history) else 0
            previous_points_mean = history["points"].mean() if len(history) else 0
            previous_top10_rate = history["position"].le(10).mean() if len(history) else 0
            previous_events_count = len(history)
            input_data = pd.DataFrame([{
                "previous_position_mean": previous_position_mean,
                "previous_points_mean": previous_points_mean,
                "previous_top10_rate": previous_top10_rate,
                "previous_events_count": previous_events_count,
                "has_previous_history": int(previous_events_count > 0),
                "season_year": prediction_season,
                "session_type": session_type,
                "rider_name": rider,
                "constructor_name": constructor,
                "team_name": team,
                "circuit_name": circuit
            }])
            try:
                probability = float(model.predict_proba(input_data)[0][1])
                prediction = int(model.predict(input_data)[0])
                st.divider()
                if prediction == 1:
                    st.success("Prediction: TOP-10")
                else:
                    st.warning("Prediction: NOT TOP-10")
                m1, m2, m3 = st.columns(3)
                m1.metric("Top-10 Probability", f"{probability * 100:.2f}%")
                m2.metric("Previous Events", fmt(previous_events_count))
                m3.metric("Historical Top-10 Rate", f"{previous_top10_rate * 100:.2f}%")
                gauge = go.Figure(go.Indicator(
                    mode="gauge+number", value=probability * 100,
                    title={"text": "Estimated Top-10 Probability"},
                    gauge={"axis": {"range": [0, 100]},
                           "steps": [{"range": [0, 50]}, {"range": [50, 100]}]}
                ))
                standard_chart(gauge, height=330)
                st.caption("Probability is a model estimate, not a guarantee or betting advice.")
            except Exception as error:
                st.error("Prediction could not be generated. Check that the model input features match the trained model.")
                st.exception(error)

# =========================================================
# 11 MACHINE LEARNING
# =========================================================
elif page == "11. Machine Learning":
    st.header("Machine Learning Model Overview")
    st.markdown("**Target variable:** `top_10` — whether a rider finishes in the Top 10.")
    st.markdown("**Algorithms used in the project:** Logistic Regression, Decision Tree, Random Forest and XGBoost.")
    if model is not None:
        st.success(f"Loaded prediction model: {type(model).__name__}")
        st.write("Model file:", str(MODEL_PATH))
        estimator = model
        if hasattr(model, "named_steps"):
            estimator = list(model.named_steps.values())[-1]
        if hasattr(estimator, "feature_importances_"):
            importances = getattr(estimator, "feature_importances_")
            names = getattr(estimator, "feature_names_in_", None)
            if names is not None and len(names) == len(importances):
                fi = pd.DataFrame({"Feature": names, "Importance": importances})
            else:
                fi = pd.DataFrame({"Feature": [f"Feature {i+1}" for i in range(len(importances))],
                                   "Importance": importances})
            fi = fi.sort_values("Importance", ascending=False).head(20)
            st.subheader("Decision Tree Feature Importance")
            standard_chart(px.bar(fi.sort_values("Importance"), x="Importance", y="Feature",
                                  orientation="h"))
            show_table(fi)
        else:
            st.info("The loaded estimator does not expose native feature_importances_.")
    else:
        st.warning("Model file is not available.")
    st.subheader("Model Development Workflow")
    workflow = pd.DataFrame({
        "CRISP-DM Phase": ["Business Understanding", "Data Understanding",
                           "Data Preparation", "Modelling", "Evaluation", "Deployment"],
        "Project Activity": [
            "Define MotoGP race outcome prediction problem",
            "Explore MotoGP records from 2020–2026",
            "Clean data and engineer historical rider features",
            "Train Logistic Regression, Decision Tree, Random Forest and XGBoost",
            "Evaluate using Accuracy, Precision, Recall, F1-score and ROC-AUC",
            "Present analytics and predictions through Streamlit"
        ]
    })
    show_table(workflow)

# =========================================================
# 12 MODEL EVALUATION
# =========================================================
elif page == "12. Model Evaluation":
    st.header("🏁 Machine Learning Model Evaluation")
    st.caption("Evaluation of MotoGP Top-10 classification models")

    st.markdown("""
    <div style="padding:18px 22px;border-left:4px solid #e32645;border-radius:12px;
                background:linear-gradient(110deg,rgba(227,38,69,.16),rgba(255,255,255,.035));">
      <div style="font-size:1.15rem;font-weight:800;">MODEL PERFORMANCE CENTRE</div>
      <div style="color:#b8bac5;margin-top:5px;">Validation comparison • 2026 hold-out test • Top-10 prediction</div>
    </div>
    """, unsafe_allow_html=True)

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
    standard_chart(fig, height=480)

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
    standard_chart(test_fig, height=390)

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

    st.subheader("Confusion Matrix and ROC Curve")
    prediction_file_candidates = [
        PROJECT_ROOT / "machine_learning" / "model_results" / "test_predictions.csv",
        PROJECT_ROOT / "machine_learning" / "modeling_results" / "test_predictions.csv",
        PROJECT_ROOT / "api_data" / "modeling_results" / "test_predictions.csv",
        PROJECT_ROOT / "machine_learning" / "test_predictions.csv",
    ]
    prediction_file = next((p for p in prediction_file_candidates if p.exists()), None)
    if prediction_file:
        pred = pd.read_csv(prediction_file)
        target_col = next((c for c in ["actual", "y_true", "top_10", "actual_top_10"] if c in pred.columns), None)
        predicted_col = next((c for c in ["predicted", "y_pred", "prediction", "predicted_top_10"] if c in pred.columns), None)
        probability_col = next((c for c in ["probability", "probability_top10", "top_10_probability", "y_score"] if c in pred.columns), None)
        if target_col and predicted_col:
            from sklearn.metrics import confusion_matrix
            cm = confusion_matrix(pred[target_col], pred[predicted_col], labels=[0, 1])
            fig = px.imshow(cm, text_auto=True, x=["Predicted Not Top-10", "Predicted Top-10"],
                            y=["Actual Not Top-10", "Actual Top-10"],
                            color_continuous_scale="Reds", title="Confusion Matrix")
            standard_chart(fig)
        else:
            st.warning("Prediction file found, but actual/predicted column names were not recognized.")
        if target_col and probability_col:
            from sklearn.metrics import roc_curve, auc
            fpr, tpr, _ = roc_curve(pred[target_col], pred[probability_col])
            roc_auc = auc(fpr, tpr)
            roc_df = pd.DataFrame({"False Positive Rate": fpr, "True Positive Rate": tpr})
            fig = px.line(roc_df, x="False Positive Rate", y="True Positive Rate",
                          title=f"ROC Curve (AUC = {roc_auc:.3f})")
            fig.add_shape(type="line", x0=0, y0=0, x1=1, y1=1,
                          line=dict(dash="dash", color="gray"))
            standard_chart(fig)
        else:
            st.caption("ROC curve needs a probability/score column in the prediction file.")
    else:
        st.caption(
            "A confusion matrix and ROC curve are not shown because a test_predictions.csv "
            "file with actual labels, predicted labels and prediction probabilities was not found. "
            "The charts above use the recorded evaluation metrics instead."
        )

# =========================================================
# 13 LATEST RESULTS (2026)
# =========================================================
elif page == "13. Latest Results (2026)":
    st.header("Latest MotoGP Results — 2026")
    st.caption(
        "Completed Sprint and Grand Prix classifications loaded from Hive."
    )
    st.info(
        "This dataset is separate from the historical 2020–2026 table. "
        "The collected extract contains 855 records from 20 completed events. "
        "Points are not included in this API extract."
    )

    if valid_latest_df.empty:
        st.warning("No completed Sprint or Race records are available in Hive.")
    else:
        event_count = valid_latest_df["event_id"].nunique()
        rider_count = valid_latest_df["rider_name"].nunique()
        race_count = int((valid_latest_df["session_type"] == "RAC").sum())
        sprint_count = int((valid_latest_df["session_type"] == "SPR").sum())

        a, b, c, d = st.columns(4)
        a.metric("Classification Records", fmt(len(valid_latest_df)))
        b.metric("Events", fmt(event_count))
        c.metric("Race Entries", fmt(race_count))
        d.metric("Sprint Entries", fmt(sprint_count))

        f1, f2, f3 = st.columns(3)
        years = sorted(valid_latest_df["season_year"].dropna().astype(int).unique())
        with f1:
            year = st.selectbox("Season", ["All"] + years, key="latest_year")
        with f2:
            session_type = st.selectbox(
                "Session", ["All", "RAC", "SPR"], key="latest_session_type"
            )
        with f3:
            events = sorted(valid_latest_df["event_name"].dropna().unique())
            event = st.selectbox("Grand Prix", ["All"] + events, key="latest_event")

        latest_filtered = valid_latest_df.copy()
        if year != "All":
            latest_filtered = latest_filtered[latest_filtered["season_year"] == year]
        if session_type != "All":
            latest_filtered = latest_filtered[
                latest_filtered["session_type"] == session_type
            ]
        if event != "All":
            latest_filtered = latest_filtered[latest_filtered["event_name"] == event]

        st.subheader("Latest Classification")
        if "session_date" in latest_filtered.columns:
            latest_filtered = latest_filtered.sort_values(
                ["session_date", "session_type", "position"], na_position="last"
            )
        columns = [
            "season_year", "event_name", "country", "circuit_name",
            "session_type", "rider_name", "rider_number", "team_name",
            "constructor_name", "position", "total_laps", "gap_to_first", "status"
        ]
        show_table(latest_filtered, columns)
        add_download_csv(
            latest_filtered, "motogp_latest_results_2026.csv",
            "Download Latest Results CSV"
        )

        st.subheader("Rider Performance — Latest Results")
        if {"rider_name", "wins", "podiums", "top_10_finishes"}.issubset(latest_rider_df.columns):
            top = latest_rider_df.groupby("rider_name", as_index=False).agg(
                wins=("wins", "sum"),
                podiums=("podiums", "sum"),
                top_10_finishes=("top_10_finishes", "sum")
            ).sort_values(["wins", "podiums"], ascending=False).head(10)
            standard_chart(px.bar(
                top.sort_values(["wins", "podiums"]),
                x="wins", y="rider_name", orientation="h",
                color="podiums", hover_data=["top_10_finishes"],
                title="Top Riders by Wins"
            ))

        with st.expander("View all Latest Results KPI views"):
            st.markdown("**Rider KPI**")
            show_table(latest_rider_df)
            st.markdown("**Team KPI**")
            show_table(latest_team_df)
            st.markdown("**Constructor KPI**")
            show_table(latest_constructor_df)
            st.markdown("**Event KPI**")
            show_table(latest_event_df)
            st.markdown("**Session KPI**")
            show_table(latest_session_df)


# =========================================================
# 14 MOTOGP LIVE TIMING
# =========================================================
elif page == "14. MotoGP Live Timing":
    st.header("🏁 MotoGP Live Timing")
    st.caption(
        "Latest timing snapshot stored in the Apache Hive Data Warehouse. "
        "The page displays the most recently collected snapshot; it is not a continuous live stream."
    )

    refresh_col, info_col = st.columns([1, 3])
    with refresh_col:
        if st.button("↻ Refresh Hive Snapshot", key="refresh_live_timing", type="primary"):
            load_live_timing.clear()
            st.rerun()
    with info_col:
        st.caption(
            "To obtain newer timing, run the Live Timing collector first so that a new snapshot is loaded into Hive."
        )

    if live_timing_df is None or live_timing_df.empty:
        st.warning(
            "No Live Timing records were returned from Hive. Check that "
            "motogp_dw.motogp_live_timing_typed contains a snapshot."
        )
    else:
        timing = live_timing_df.copy()

        # Normalize numeric columns for sorting, KPIs and charts.
        for column in [
            "position", "timing_order", "rider_number", "number_of_laps",
            "last_lap", "gap_first"
        ]:
            if column in timing.columns:
                timing[column] = pd.to_numeric(timing[column], errors="coerce")

        if "position" in timing.columns:
            timing = timing.sort_values(
                ["position", "timing_order"] if "timing_order" in timing.columns else ["position"],
                na_position="last"
            )

        first_row = timing.iloc[0]
        event_name = first_row.get("event_name", "Unknown event")
        session_name = first_row.get("session_name", "Unknown session")
        session_status = first_row.get("session_status", "Unknown status")
        fetched_at = first_row.get("fetched_at_utc", "Not available")

        st.markdown(
            f"""
            <div style="
                padding:16px 20px; margin:8px 0 18px; border-radius:14px;
                background:linear-gradient(110deg,rgba(227,38,69,.18),rgba(255,255,255,.035));
                border:1px solid rgba(227,38,69,.35);">
                <div style="font-size:1.2rem;font-weight:800;">{event_name}</div>
                <div style="color:#bfc1cb;margin-top:5px;">
                    Session: {session_name} &nbsp; | &nbsp; Status: {session_status}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )
        st.caption(f"Snapshot fetched at (UTC): {fetched_at}")

        # Resolve the circuit from the event title because the current
        # Live Timing endpoint does not provide a dedicated circuit_name field.
        event_lower = str(event_name).lower()
        event_circuit_map = {
            "qatar": "Lusail International Circuit",
            "thailand": "Chang International Circuit",
            "buriram": "Chang International Circuit",
            "americas": "Circuit of the Americas",
            "united states": "Circuit of the Americas",
            "jerez": "Circuito de Jerez",
            "spanish grand prix": "Circuito de Jerez",
            "france": "Bugatti Circuit",
            "le mans": "Bugatti Circuit",
            "catalan": "Circuit de Barcelona-Catalunya",
            "catalunya": "Circuit de Barcelona-Catalunya",
            "italian": "Mugello Circuit",
            "mugello": "Mugello Circuit",
            "dutch": "TT Circuit Assen",
            "assen": "TT Circuit Assen",
            "german": "Sachsenring",
            "sachsenring": "Sachsenring",
            "austrian": "Red Bull Ring",
            "spielberg": "Red Bull Ring",
            "czech": "Automotodrom Brno",
            "brno": "Automotodrom Brno",
            "hungarian": "Balaton Park Circuit",
            "balaton": "Balaton Park Circuit",
            "san marino": "Misano World Circuit Marco Simoncelli",
            "emilia-romagna": "Misano World Circuit Marco Simoncelli",
            "misano": "Misano World Circuit Marco Simoncelli",
            "japan": "Mobility Resort Motegi",
            "motegi": "Mobility Resort Motegi",
            "indonesia": "Mandalika International Street Circuit",
            "mandalika": "Mandalika International Street Circuit",
            "australian": "Phillip Island Grand Prix Circuit",
            "phillip island": "Phillip Island Grand Prix Circuit",
            "malaysia": "Sepang International Circuit",
            "sepang": "Sepang International Circuit",
            "portugal": "Algarve International Circuit",
            "portimao": "Algarve International Circuit",
            "valencia": "Circuit Ricardo Tormo",
        }
        circuit_name = next(
            (circuit for keyword, circuit in event_circuit_map.items() if keyword in event_lower),
            str(event_name)
        )

        st.divider()
        st.subheader("🏟️ Grand Prix Circuit")
        circuit_photo, circuit_layout = get_circuit_images(circuit_name)
        circuit_left, circuit_right = st.columns([1.35, 1])
        with circuit_left:
            st.markdown(f"**{circuit_name}**")
            if circuit_photo:
                st.image(circuit_photo, use_container_width=True, caption="Circuit photograph")
            else:
                st.info("Circuit photograph is not available in the image sources.")
        with circuit_right:
            st.markdown("**Track Layout**")
            if circuit_layout:
                st.image(circuit_layout, use_container_width=True, caption="Circuit layout")
            else:
                st.info("Track layout image is not available in the image sources.")
        st.caption(
            "Circuit identification is inferred from the Grand Prix event title because "
            "the Live Timing snapshot does not include a circuit_name field."
        )

        classified = timing[
            pd.to_numeric(timing.get("position", pd.Series(index=timing.index, dtype=float)),
                          errors="coerce") > 0
        ].copy()
        unclassified_count = len(timing) - len(classified)
        on_pit_count = (
            int(timing["on_pit"].fillna(False).astype(bool).sum())
            if "on_pit" in timing.columns else 0
        )
        max_laps = (
            int(pd.to_numeric(timing["number_of_laps"], errors="coerce").max())
            if "number_of_laps" in timing.columns
            and pd.to_numeric(timing["number_of_laps"], errors="coerce").notna().any()
            else 0
        )

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Riders in Snapshot", fmt(len(timing)))
        k2.metric("Classified Positions", fmt(len(classified)))
        k3.metric("Unclassified / No Position", fmt(unclassified_count))
        k4.metric("Riders on Pit", fmt(on_pit_count))

        st.divider()
        st.subheader("🏍️ Rider Gallery")
        st.caption(
            "Rider portraits are loaded from dashboard/assets/riders. "
            "A neutral placeholder is shown when a local portrait is unavailable."
        )
        gallery_data = timing.copy()
        if "position" in gallery_data.columns:
            gallery_data["_position_sort"] = pd.to_numeric(
                gallery_data["position"], errors="coerce"
            )
            gallery_data = gallery_data.sort_values(
                ["_position_sort", "timing_order"]
                if "timing_order" in gallery_data.columns
                else ["_position_sort"],
                na_position="last"
            )

        rider_cols_per_row = 4
        for row_start in range(0, len(gallery_data), rider_cols_per_row):
            gallery_cols = st.columns(rider_cols_per_row)
            row_data = gallery_data.iloc[row_start:row_start + rider_cols_per_row]
            for card_col, (_, rider_row) in zip(gallery_cols, row_data.iterrows()):
                # Live Timing supplies rider_name as a first name/short name
                # and rider_surname separately. Join them to match local PNG names.
                rider_first_name = str(rider_row.get("rider_name", "")).strip()
                rider_surname = str(rider_row.get("rider_surname", "")).strip()
                rider_name = " ".join(
                    part for part in [rider_first_name, rider_surname]
                    if part and part.lower() != "nan"
                ) or "Unknown Rider"
                rider_team = str(rider_row.get("team_name", "Team not available"))
                rider_position = pd.to_numeric(
                    pd.Series([rider_row.get("position")]), errors="coerce"
                ).iloc[0]
                rider_number = rider_row.get("rider_number", "—")
                rider_image = get_rider_image(rider_name)
                with card_col:
                    with st.container(border=True):
                        if rider_image:
                            st.image(str(rider_image), use_container_width=True)
                        else:
                            initials = "".join(
                                part[0] for part in rider_name.split()[:2] if part
                            ).upper() or "🏍️"
                            st.markdown(
                                f"<div style='height:150px;display:flex;align-items:center;"
                                f"justify-content:center;background:linear-gradient(135deg,#252936,#11131a);"
                                f"border-radius:10px;color:white;font-size:2.5rem;font-weight:800;'>"
                                f"{initials}</div>",
                                unsafe_allow_html=True
                            )
                        st.markdown(f"**{rider_name}**")
                        if pd.notna(rider_position) and rider_position > 0:
                            st.caption(f"P{int(rider_position)} · #{rider_number}")
                        else:
                            st.caption(f"No classified position · #{rider_number}")
                        st.caption(rider_team)

        st.divider()
        st.subheader("Live Timing Leaderboard")

        if not classified.empty and {"rider_name", "position"}.issubset(classified.columns):
            classified = classified.copy()
            if "rider_surname" in classified.columns:
                classified["rider_display_name"] = (
                    classified["rider_name"].fillna("").astype(str).str.strip()
                    + " "
                    + classified["rider_surname"].fillna("").astype(str).str.strip()
                ).str.strip()
            else:
                classified["rider_display_name"] = classified["rider_name"].astype(str)

            leaderboard_columns = [
                column for column in [
                    "position", "rider_number", "rider_display_name", "team_name",
                    "lap_time", "gap_first", "gap_previous", "number_of_laps",
                    "last_lap_time", "last_lap", "on_pit"
                ] if column in classified.columns
            ]

            chart_data = classified.copy()
            chart_data["position"] = pd.to_numeric(chart_data["position"], errors="coerce")
            chart_data = chart_data.sort_values("position", ascending=False)
            chart_data["position_label"] = "P" + chart_data["position"].astype(int).astype(str)

            if "rider_display_name" in chart_data.columns:
                fig = px.bar(
                    chart_data,
                    x="position",
                    y="rider_display_name",
                    orientation="h",
                    color="position",
                    text="position_label",
                    hover_data=[
                        column for column in [
                            "rider_number", "team_name", "lap_time",
                            "gap_first", "gap_previous", "number_of_laps"
                        ] if column in chart_data.columns
                    ],
                    title="Rider Track Positions"
                )
                fig.update_layout(
                    yaxis_title="Rider",
                    xaxis_title="Position",
                    xaxis=dict(autorange="reversed", dtick=1),
                    showlegend=False
                )
                standard_chart(fig, height=max(420, 38 * len(chart_data)))

            st.dataframe(
                classified[leaderboard_columns],
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("No classified rider positions are available in this snapshot.")

        if unclassified_count:
            st.subheader("Riders Without a Classified Position")
            unclassified_columns = [
                column for column in [
                    "rider_number", "rider_name", "team_name",
                    "status_name", "number_of_laps", "lap_time", "on_pit"
                ] if column in timing.columns
            ]
            show_table(timing.loc[
                pd.to_numeric(timing["position"], errors="coerce").fillna(-1) <= 0
            ], unclassified_columns)

        st.subheader("Snapshot Details")
        details_columns = [
            column for column in [
                "fetched_at_utc", "event_name", "session_name", "session_status",
                "rider_id", "rider_number", "rider_name", "rider_surname",
                "position", "lap_time", "number_of_laps", "last_lap_time",
                "last_lap", "status_name", "gap_first", "gap_previous",
                "on_pit", "team_name", "bike_name"
            ] if column in timing.columns
        ]
        with st.expander("View complete timing records"):
            show_table(timing, details_columns)

        add_download_csv(
            timing,
            "motogp_live_timing_hive_snapshot.csv",
            "Download Live Timing Snapshot CSV"
        )


# =========================================================
# FOOTER
# =========================================================
st.divider()
st.caption(
    "MotoGP Predictive Analytics | Apache Hive Data Warehouse | "
    "Python | Streamlit | Plotly | Scikit-learn | CRISP-DM"
)
