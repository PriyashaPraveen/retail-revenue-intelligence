import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

from analysis import (
    SERIES,
    SECTORS,
    TOTAL,
    INVENTORY,
    RATIO,
    load_data,
    prepare_data,
    executive_kpis,
    sector_snapshot,
    indexed_growth,
    growth_risk_matrix,
    correlation_matrix,
    seasonal_patterns,
    inventory_analysis,
    data_quality,
    source_coverage
)

# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="Beyond the Sale | Retail Intelligence",
    layout="wide",
    initial_sidebar_state="expanded"
)

NAVY = "#051C2C"
BLUE = "#003B70"
MID_BLUE = "#3378A8"
LIGHT_BLUE = "#A6C8E1"
PALE_BLUE = "#E8F0F7"
GREY = "#64748B"
LIGHT_GREY = "#E2E8F0"
RED = "#B54B4B"
WHITE = "#FFFFFF"

PALETTE = [
    "#003B70",
    "#3378A8",
    "#74A9CF",
    "#9DAFC0",
    "#051C2C",
    "#4F728C",
    "#A6C8E1"
]

# =========================================================
# VISUAL DESIGN
# =========================================================

st.markdown("""
<style>

.stApp {
    background-color: #FFFFFF;
    color: #051C2C;
}

.block-container {
    max-width: 1450px;
    padding-top: 2.5rem;
    padding-bottom: 4rem;
}

[data-testid="stSidebar"] {
    background-color: #F3F6F9;
    border-right: 1px solid #E2E8F0;
}

[data-testid="stMetric"] {
    background: #FFFFFF;
    border: none;
    border-top: 3px solid #003B70;
    border-bottom: 1px solid #DCE3EA;
    padding: 18px 6px 18px 6px;
    border-radius: 0px;
}

[data-testid="stMetricValue"] {
    color: #003B70;
    font-size: 34px;
    font-weight: 650;
}

[data-testid="stMetricLabel"] {
    color: #475569;
    font-size: 13px;
