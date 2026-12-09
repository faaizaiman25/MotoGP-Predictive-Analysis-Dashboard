import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import joblib
import unicodedata
import re
import json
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