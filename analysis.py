import io
import requests
import pandas as pd
import numpy as np
import streamlit as st

# =========================================================
# DATA SOURCE
# U.S. Census Bureau data distributed through FRED
# =========================================================

SERIES = {
    "Total retail and food services": "RSAFS",
    "Motor vehicles and parts": "RSMVPD",
    "Grocery stores": "RSGCS",
    "Food services and drinking places": "RSFSDP",
    "Clothing and accessories": "RSCCAS",
    "Nonstore retailers": "RSNSR",
    "Building materials and garden equipment": "RSBMGESD",
    "Furniture and home furnishings": "RSFHFS",
    "Electronics and appliances": "RSEAS",
    "Health and personal care": "RSDBS",
    "Sporting goods and hobbies": "RSSGHBMS",
    "General merchandise": "RSGMS",
    "Retail inventories": "RETAILIMSA",
    "Inventory-to-sales ratio": "RETAILIRSA"
}

TOTAL = "Total retail and food services"
INVENTORY = "Retail inventories"
RATIO = "Inventory-to-sales ratio"

SECTORS = [
    name for name in SERIES
    if name not in [TOTAL, INVENTORY, RATIO]
]


# =========================================================
# 1. AUTOMATED DATA INGESTION
# =========================================================

def fetch_series(series_id):
    url = "https://fred.stlouisfed.org/graph/fredgraph.csv"

    response = requests.get(
        url,
        params={
            "id": series_id,
            "cosd": "2019-01-01"
        },
        timeout=25
    )

    response.raise_for_status()

    df = pd.read_csv(io.StringIO(response.text))

    if df.shape[1] != 2:
        raise ValueError("Unexpected source format")

    df.columns = ["Date", "Value"]

    df["Date"] = pd.to_datetime(
        df["Date"], errors="coerce"
    )

    df["Value"] = pd.to_numeric(
        df["Value"], errors="coerce"
    )

    df = (
        df.dropna(subset=["Date"])
        .drop_duplicates(subset=["Date"])
        .sort_values("Date")
    )

    if df["Value"].notna().sum() == 0:
        raise ValueError("No valid observations")

    return df


def load_data():
    return _load_data_cached(tuple(SERIES.items()))


@st.cache_data(ttl=3600, show_spinner=False)
def _load_data_cached(series_map):
    from concurrent.futures import ThreadPoolExecutor

    frames = []
    errors = []

    def retrieve(item):
        name, series_id = item
