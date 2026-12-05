import io
import requests
import pandas as pd
import numpy as np
import streamlit as st
from concurrent.futures import ThreadPoolExecutor

# DATA SOURCE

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

# 01. AUTOMATED DATA INGESTION

def fetch_series(series_id):

    url = "https://fred.stlouisfed.org/graph/fredgraph.csv"

    response = requests.get(
        url,
        params={
            "id": series_id,
            "cosd": "2019-01-01"
        },
        timeout=30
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

    frames = []
    errors = []

    def retrieve(item):

        name, series_id = item

        try:

            df = fetch_series(series_id)
            df["Series"] = name
            df["SeriesID"] = series_id

            return df, None

        except Exception as e:

            return None, f"{name}: {e}"

    with ThreadPoolExecutor(max_workers=6) as executor:

        results = list(
            executor.map(retrieve, series_map)
        )

    for frame, error in results:

        if frame is not None:
            frames.append(frame)

        if error is not None:
            errors.append(error)

    if not frames:

        return pd.DataFrame(
            columns=[
                "Date", "Value",
                "Series", "SeriesID"
            ]
        ), errors

    raw = pd.concat(
        frames,
        ignore_index=True
    )

    return raw, errors


# 02. DATA CLEANING AND FEATURE ENGINEERING

@st.cache_data(ttl=3600, show_spinner=False)
def prepare_data(raw):

    if raw.empty:
        return pd.DataFrame()

    df = raw.copy()

    df["Date"] = pd.to_datetime(
        df["Date"], errors="coerce"
    )

    df["Value"] = pd.to_numeric(
        df["Value"], errors="coerce"
    )

    df = df.dropna(
        subset=["Date", "Series"]
    )

    df["Date"] = (
        df["Date"]
        .dt.to_period("M")
        .dt.to_timestamp()
    )

    df = df.drop_duplicates(
        subset=["Series", "Date"]
    )

    frames = []

    for name, group in df.groupby("Series"):

        group = group.sort_values("Date")

        series_id = group["SeriesID"].iloc[0]

        dates = pd.date_range(
            start=group["Date"].min(),
            end=group["Date"].max(),
            freq="MS"
        )

        group = (
            group.set_index("Date")
            .reindex(dates)
        )

        group.index.name = "Date"

        group["Series"] = name
        group["SeriesID"] = series_id

        group = group.reset_index()

        values = group["Value"].replace(
            0, np.nan
        )

        group["MoM"] = (
            values.pct_change(
                periods=1,
                fill_method=None
            ) * 100
        )

        group["YoY"] = (
            values.pct_change(
                periods=12,
                fill_method=None
            ) * 100
        )

        group["Rolling3M"] = (
            group["Value"]
            .rolling(3, min_periods=3)
            .mean()
        )

        group["Volatility12M"] = (
            group["MoM"]
            .rolling(12, min_periods=12)
            .std()
        )

        previous_growth = group["MoM"].shift(1)

        rolling_mean = (
            previous_growth
            .rolling(12, min_periods=12)
            .mean()
        )

        rolling_std = (
            previous_growth
            .rolling(12, min_periods=12)
            .std()
            .replace(0, np.nan)
        )

        group["ZScore"] = (
            (group["MoM"] - rolling_mean)
            / rolling_std
        )

        group["Anomaly"] = (
            group["ZScore"].abs() >= 2
        )

        group["Year"] = group["Date"].dt.year
        group["Month"] = group["Date"].dt.month

        frames.append(group)

    if not frames:
        return pd.DataFrame()

    result = pd.concat(
        frames,
        ignore_index=True
    )

    result = result.replace(
        [np.inf, -np.inf],
        np.nan
    )

    return result.sort_values(
        ["Series", "Date"]
    ).reset_index(drop=True)


# 03. EXECUTIVE KPIs

def latest_observation(data, series_name):

    subset = data[
        data["Series"] == series_name
    ].dropna(subset=["Value"])

    if subset.empty:
        return None

    return subset.sort_values("Date").iloc[-1]


def executive_kpis(data):

    return {
        "retail": latest_observation(
            data, TOTAL
        ),
        "inventory": latest_observation(
            data, INVENTORY
        ),
        "ratio": latest_observation(
            data, RATIO
        )
    }


# 04. SECTOR PERFORMANCE

def sector_snapshot(data):

    if data.empty:
        return pd.DataFrame(), None

    valid = data[
        data["Series"].isin(SECTORS)
    ].dropna(
        subset=["Value", "YoY"]
    ).copy()

    if valid.empty:
        return pd.DataFrame(), None

    sector_count = valid["Series"].nunique()

    coverage = (
        valid.groupby("Date")["Series"]
        .nunique()
    )

    common_dates = coverage[
        coverage == sector_count
    ].index

    if len(common_dates) == 0:
        return pd.DataFrame(), None

    comparison_date = common_dates.max()

    snapshot = valid[
        valid["Date"] == comparison_date
    ].copy()

    snapshot = snapshot.sort_values(
        "YoY",
        ascending=False
    ).reset_index(drop=True)

    return snapshot, comparison_date


# 05. INDEXED SECTOR GROWTH

def indexed_growth(data, selected_sectors):

    if data.empty or not selected_sectors:
        return pd.DataFrame()

    subset = data[
        data["Series"].isin(selected_sectors)
    ].copy()

    if subset.empty:
        return pd.DataFrame()

    pivot = subset.pivot_table(
        index="Date",
        columns="Series",
        values="Value",
        aggfunc="first"
    ).sort_index()

    pivot = pivot.reindex(
        columns=selected_sectors
    )

    valid_baseline = (
        pivot.notna().all(axis=1)
        & pivot.gt(0).all(axis=1)
    )

    common = pivot.loc[valid_baseline]

    if common.empty:
        return pd.DataFrame()

    base_date = common.index[0]
    baseline = common.iloc[0]

    indexed = (
        pivot.loc[base_date:]
        .divide(baseline)
        * 100
    )

    indexed.index.name = "Date"
    indexed.columns.name = "Series"

    result = (
        indexed.reset_index()
        .melt(
            id_vars="Date",
            var_name="Series",
            value_name="Index"
        )
        .dropna(subset=["Index"])
    )

    return result


# 06. GROWTH-RISK MATRIX

def growth_risk_matrix(data):

    if data.empty:
        return pd.DataFrame()

    snapshot, comparison_date = sector_snapshot(data)

    if snapshot.empty:
        return pd.DataFrame()

    risk = snapshot.dropna(
        subset=[
            "YoY",
            "Volatility12M",
            "Value"
        ]
    ).copy()

    risk = risk[
        risk["Value"] > 0
    ].copy()

    if risk.empty:
        return risk

    risk["GrowthProfile"] = np.select(
        [
            risk["YoY"] < 0,
            risk["YoY"] >= 5
        ],
        [
            "Contracting",
            "Strong nominal growth"
        ],
        default="Moderate growth"
    )

    return risk.reset_index(drop=True)


# 07. CORRELATION ANALYSIS

def correlation_matrix(data):

    if data.empty:
        return pd.DataFrame()

    pivot = data.pivot_table(
        index="Date",
        columns="Series",
        values="MoM",
        aggfunc="first"
    )

    if pivot.empty:
        return pd.DataFrame()

    return pivot.corr(
        method="pearson",
        min_periods=12
    )


# 08. MONTHLY GROWTH PATTERNS

def seasonal_patterns(data, series_name):

    subset = data[
        data["Series"] == series_name
    ].dropna(subset=["MoM"])

    if subset.empty:
        return pd.DataFrame()

    pivot = subset.pivot_table(
        index="Year",
        columns="Month",
        values="MoM",
        aggfunc="mean"
    )

    pivot = pivot.reindex(
        columns=range(1, 13)
    )

    return pivot.sort_index()


# 09. INVENTORY AND DEMAND ANALYSIS

def inventory_analysis(data):

    if data.empty:
        return pd.DataFrame()

    subset = data[
        data["Series"].isin(
            [TOTAL, INVENTORY]
        )
    ].copy()

    if subset.empty:
        return pd.DataFrame()

    pivot = subset.pivot_table(
        index="Date",
        columns="Series",
        values="YoY",
        aggfunc="first"
    )

    if (
        TOTAL not in pivot.columns
        or INVENTORY not in pivot.columns
    ):
        return pd.DataFrame()

    pivot = pivot.dropna(
        subset=[TOTAL, INVENTORY]
    ).copy()

    if pivot.empty:
        return pd.DataFrame()

    pivot["GrowthGap"] = (
        pivot[INVENTORY]
        - pivot[TOTAL]
    )

    return (
        pivot.reset_index()
        .sort_values("Date")
        .reset_index(drop=True)
    )


# 10. DATA QUALITY AUDIT

def data_quality(raw, prepared):

    available_series = (
        prepared.loc[
            prepared["Value"].notna(),
            "Series"
        ].nunique()
        if not prepared.empty
        else 0
    )

    return {
        "Raw source observations": int(len(raw)),

        "Valid numeric observations": int(
            prepared["Value"].notna().sum()
        ) if not prepared.empty else 0,

        "Missing monthly values": int(
            prepared["Value"].isna().sum()
        ) if not prepared.empty else 0,

        "Duplicate source records": int(
            raw.duplicated(
                subset=["Series", "Date"]
            ).sum()
        ) if not raw.empty else 0,

        "Available economic series": int(
            available_series
        ),

        "Unavailable economic series": int(
            len(SERIES) - available_series
        )
    }


# 11. SOURCE COVERAGE AND FRESHNESS

def source_coverage(data):

    rows = []

    for name, series_id in SERIES.items():

        subset = data[
            data["Series"] == name
        ].copy()

        valid = subset.dropna(
            subset=["Value"]
        )

        if valid.empty:

            rows.append({
                "Economic series": name,
                "FRED identifier": series_id,
                "First observation": "N/A",
                "Latest observation": "N/A",
                "Valid observations": 0,
                "Missing observations": int(
                    len(subset)
                ),
                "Status": "Unavailable"
            })

        else:

            rows.append({
                "Economic series": name,
                "FRED identifier": series_id,

                "First observation": (
                    valid["Date"].min()
                    .strftime("%Y-%m")
                ),

                "Latest observation": (
                    valid["Date"].max()
                    .strftime("%Y-%m")
                ),

                "Valid observations": int(
                    len(valid)
                ),

                "Missing observations": int(
                    subset["Value"].isna().sum()
                ),

                "Status": "Available"
            })

    return pd.DataFrame(rows)


# END OF ANALYSIS.PY
