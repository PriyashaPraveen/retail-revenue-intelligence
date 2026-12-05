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


@st.cache_data(ttl=86400, show_spinner=False)
def load_data():
    from concurrent.futures import ThreadPoolExecutor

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
            return None, f"{name}: {str(e)}"

    with ThreadPoolExecutor(max_workers=6) as executor:
        results = executor.map(
            retrieve, SERIES.items()
        )

        for frame, error in results:
            if frame is not None:
                frames.append(frame)

            if error:
                errors.append(error)

    if not frames:
        raise RuntimeError(
            "No data could be retrieved from FRED."
        )

    raw = pd.concat(frames, ignore_index=True)

    return raw, errors


# =========================================================
# 2. DATA CLEANING AND FEATURE ENGINEERING
# =========================================================

@st.cache_data(show_spinner=False)
def prepare_data(raw):
    df = raw.copy()

    df["Date"] = pd.to_datetime(df["Date"])

    df["Value"] = pd.to_numeric(
        df["Value"], errors="coerce"
    )

    df = df.drop_duplicates(
        subset=["Series", "Date"]
    )

    df = df.sort_values(["Series", "Date"])

    frames = []

    for name, group in df.groupby("Series"):
        group = group.set_index("Date").sort_index()

        # Reindex to calendar months so missing months
        # do not distort growth calculations.
        group = group.asfreq("MS")

        group["Series"] = name
        group["SeriesID"] = SERIES[name]

        group["MoM"] = (
            group["Value"].pct_change(
                periods=1, fill_method=None
            ) * 100
        )

        group["YoY"] = (
            group["Value"].pct_change(
                periods=12, fill_method=None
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

        historical_mean = (
            group["MoM"]
            .shift(1)
            .rolling(12, min_periods=12)
            .mean()
        )

        historical_std = (
            group["MoM"]
            .shift(1)
            .rolling(12, min_periods=12)
            .std()
            .replace(0, np.nan)
        )

        group["ZScore"] = (
            group["MoM"] - historical_mean
        ) / historical_std

        group["Anomaly"] = (
            group["ZScore"].abs() >= 2
        )

        frames.append(group.reset_index())

    result = pd.concat(
        frames, ignore_index=True
    )

    result["Year"] = result["Date"].dt.year
    result["Month"] = result["Date"].dt.month

    result = result.replace(
        [np.inf, -np.inf], np.nan
    )

    return result


# =========================================================
# 3. EXECUTIVE KPIs
# =========================================================

def latest_observation(df, series):
    subset = df[
        (df["Series"] == series)
        & df["Value"].notna()
    ].sort_values("Date")

    if subset.empty:
        return None

    return subset.iloc[-1]


def executive_kpis(df):
    retail = latest_observation(df, TOTAL)
    inventory = latest_observation(df, INVENTORY)
    ratio = latest_observation(df, RATIO)

    return {
        "retail": retail,
        "inventory": inventory,
        "ratio": ratio
    }


# =========================================================
# 4. SECTOR BENCHMARKING
# =========================================================

def sector_snapshot(df):
    sectors = df[
        df["Series"].isin(SECTORS)
        & df["Value"].notna()
        & df["YoY"].notna()
    ].copy()

    if sectors.empty:
        return pd.DataFrame(), None

    # Compare sectors using the same observation month.
    coverage = (
        sectors.groupby("Date")["Series"]
        .nunique()
    )

    max_coverage = coverage.max()

    eligible_dates = coverage[
        coverage >= max_coverage
    ]

    comparison_date = eligible_dates.index.max()

    snapshot = sectors[
        sectors["Date"] == comparison_date
    ].copy()

    snapshot = snapshot.sort_values(
        "YoY", ascending=False
    )

    return snapshot, comparison_date


# =========================================================
# 5. INDEXED GROWTH ANALYSIS
# =========================================================

def indexed_growth(df, series_names):
    subset = df[
        df["Series"].isin(series_names)
    ].copy()

    if subset.empty:
        return pd.DataFrame()

    pivot = subset.pivot(
        index="Date",
        columns="Series",
        values="Value"
    ).sort_index()

    pivot = pivot.dropna(axis=1, how="all")

    if pivot.empty:
        return pd.DataFrame()

    common = pivot.dropna()

    if common.empty:
        return pd.DataFrame()

    base_date = common.index[0]
    base = common.iloc[0].replace(0, np.nan)

    indexed = (
        pivot.loc[base_date:]
        .div(base)
        .mul(100)
    )

    return (
        indexed.reset_index()
        .melt(
            id_vars="Date",
            var_name="Series",
            value_name="Index"
        )
    )


# =========================================================
# 6. GROWTH AND VOLATILITY MATRIX
# =========================================================

def growth_risk_matrix(df):
    snapshot, date = sector_snapshot(df)

    if snapshot.empty:
        return snapshot

    snapshot = snapshot.dropna(
        subset=["YoY", "Volatility12M"]
    ).copy()

    snapshot["GrowthProfile"] = np.select(
        [
            snapshot["YoY"] >= 5,
            snapshot["YoY"] < 0
        ],
        [
            "Strong nominal growth",
            "Contracting"
        ],
        default="Moderate growth"
    )

    return snapshot


# =========================================================
# 7. CORRELATION ANALYSIS
# =========================================================

def correlation_matrix(df):
    subset = df[
        df["Series"].isin(SECTORS)
    ]

    pivot = subset.pivot(
        index="Date",
        columns="Series",
        values="MoM"
    )

    return pivot.corr(
        method="pearson",
        min_periods=12
    )


# =========================================================
# 8. SEASONAL PATTERN ANALYSIS
# =========================================================

def seasonal_patterns(df, series):
    subset = df[
        (df["Series"] == series)
        & df["MoM"].notna()
    ].copy()

    return subset.pivot_table(
        index="Year",
        columns="Month",
        values="MoM",
        aggfunc="mean"
    ).reindex(columns=range(1, 13))


# =========================================================
# 9. INVENTORY AND DEMAND ANALYSIS
# =========================================================

def inventory_analysis(df):
    subset = df[
        df["Series"].isin([TOTAL, INVENTORY])
    ]

    pivot = subset.pivot(
        index="Date",
        columns="Series",
        values="YoY"
    ).sort_index()

    if TOTAL not in pivot.columns:
        return pd.DataFrame()

    if INVENTORY not in pivot.columns:
        return pd.DataFrame()

    pivot = pivot.dropna()

    pivot["GrowthGap"] = (
        pivot[INVENTORY] - pivot[TOTAL]
    )

    return pivot.reset_index()


# =========================================================
# 10. DATA QUALITY AUDIT
# =========================================================

def data_quality(raw, prepared):
    return {
        "Source observations": len(raw),
        "Available series": raw["Series"].nunique(),
        "Missing source values": int(
            raw["Value"].isna().sum()
        ),
        "Duplicate source observations": int(
            raw.duplicated(
                subset=["Series", "Date"]
            ).sum()
        ),
        "Valid prepared observations": int(
            prepared["Value"].notna().sum()
        )
    }


def source_coverage(df):
    return (
        df.dropna(subset=["Value"])
        .groupby("Series", as_index=False)
        .agg(
            FirstObservation=("Date", "min"),
            LatestObservation=("Date", "max"),
            Observations=("Value", "count")
        )
    )
