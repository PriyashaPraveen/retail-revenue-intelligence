import pandas as pd
import numpy as np
import requests
import zipfile
import io
import streamlit as st

DATA_URL = (
    "https://archive.ics.uci.edu/static/public/352/"
    "online+retail.zip"
)


# 1. DATA INGESTION
@st.cache_data(show_spinner=False)
def load_data():
    response = requests.get(DATA_URL, timeout=120)
    response.raise_for_status()

    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        filename = next(
            name for name in archive.namelist()
            if name.lower().endswith(".xlsx")
        )

        with archive.open(filename) as file:
            df = pd.read_excel(
                io.BytesIO(file.read()),
                engine="openpyxl"
            )

    return df


# 2. DATA CLEANING & FEATURE ENGINEERING
@st.cache_data(show_spinner=False)
def clean_data(raw):
    df = raw.copy()

    df["InvoiceNo"] = df["InvoiceNo"].astype(str)
    df["StockCode"] = df["StockCode"].astype(str)

    df["InvoiceDate"] = pd.to_datetime(
        df["InvoiceDate"], errors="coerce"
    )

    df["Quantity"] = pd.to_numeric(
        df["Quantity"], errors="coerce"
    )

    df["UnitPrice"] = pd.to_numeric(
        df["UnitPrice"], errors="coerce"
    )

    df = df.dropna(
        subset=["InvoiceDate", "Quantity", "UnitPrice"]
    )

    df = df[df["UnitPrice"] > 0].copy()

    df["Description"] = (
        df["Description"]
        .fillna("Unknown product")
        .str.strip()
    )

    df["IsCancellation"] = (
        df["InvoiceNo"].str.upper().str.startswith("C")
        & (df["Quantity"] < 0)
    )

    df["IsSale"] = (
        ~df["InvoiceNo"].str.upper().str.startswith("C")
        & (df["Quantity"] > 0)
    )

    df = df[
        df["IsSale"] | df["IsCancellation"]
    ].copy()

    df["TransactionValue"] = (
        df["Quantity"] * df["UnitPrice"]
    )

    df["GrossSales"] = np.where(
        df["IsSale"], df["TransactionValue"], 0
    )

    df["CancellationValue"] = np.where(
        df["IsCancellation"],
        df["TransactionValue"].abs(),
        0
    )

    df["Month"] = (
        df["InvoiceDate"].dt.to_period("M").astype(str)
    )

    df["Hour"] = df["InvoiceDate"].dt.hour
    df["Day"] = df["InvoiceDate"].dt.day_name()

    return df


# 3. DATA QUALITY AUDIT
def data_quality(raw, clean):
    return {
        "Original records": len(raw),
        "Analyzed records": len(clean),
        "Excluded records": len(raw) - len(clean),
        "Missing customer IDs": int(
            raw["CustomerID"].isna().sum()
        ),
        "Exact duplicate rows": int(
            raw.duplicated().sum()
        ),
        "Countries": clean["Country"].nunique()
    }


# 4. COMMERCIAL KPIs
def calculate_kpis(df):
    sales = df[df["IsSale"]]

    gross = df["GrossSales"].sum()
    cancelled = df["CancellationValue"].sum()
    net = gross - cancelled

    orders = sales["InvoiceNo"].nunique()

    customer_orders = (
        sales.dropna(subset=["CustomerID"])
        .groupby("CustomerID")["InvoiceNo"]
        .nunique()
    )

    repeat_rate = (
        (customer_orders > 1).mean() * 100
        if len(customer_orders) else 0
    )

    return {
        "gross_sales": gross,
        "cancellation_value": cancelled,
        "net_revenue": net,
        "cancellation_rate": (
            cancelled / gross * 100 if gross else 0
        ),
        "orders": orders,
        "customers": len(customer_orders),
        "average_order_value": (
            gross / orders if orders else 0
        ),
        "repeat_rate": repeat_rate
    }


# 5. MONTHLY REVENUE PERFORMANCE
def monthly_performance(df):
    monthly = (
        df.groupby("Month", as_index=False)
        .agg(
            GrossSales=("GrossSales", "sum"),
            CancellationValue=("CancellationValue", "sum")
        )
        .sort_values("Month")
    )

    monthly["NetRevenue"] = (
        monthly["GrossSales"]
        - monthly["CancellationValue"]
    )

    monthly["CancellationRate"] = (
        monthly["CancellationValue"]
        .div(monthly["GrossSales"].replace(0, np.nan))
        .mul(100)
    )

    return monthly


# 6. PRODUCT-LEVEL REVENUE LEAKAGE
def product_performance(df):
    products = (
        df.groupby("StockCode")
        .agg(
            Description=("Description", "first"),
            GrossSales=("GrossSales", "sum"),
            CancellationValue=("CancellationValue", "sum")
        )
        .reset_index()
    )

    products["NetRevenue"] = (
        products["GrossSales"]
        - products["CancellationValue"]
    )

    products["CancellationRate"] = (
        products["CancellationValue"]
        .div(products["GrossSales"].replace(0, np.nan))
        .mul(100)
    )

    return products.sort_values(
        "CancellationValue", ascending=False
    )


# 7. CUSTOMER REVENUE CONCENTRATION
def customer_pareto(df):
    sales = df[
        df["IsSale"] & df["CustomerID"].notna()
    ]

    customers = (
        sales.groupby("CustomerID")["GrossSales"]
        .sum()
        .sort_values(ascending=False)
        .reset_index()
    )

    total = customers["GrossSales"].sum()

    customers["CumulativeRevenuePct"] = (
        customers["GrossSales"].cumsum() / total * 100
    )

    customers["CustomerPct"] = (
        np.arange(1, len(customers) + 1)
        / max(len(customers), 1) * 100
    )

    return customers


# 8. RFM CUSTOMER SEGMENTATION
def rfm_analysis(df):
    sales = df[
        df["IsSale"] & df["CustomerID"].notna()
    ].copy()

    snapshot = df["InvoiceDate"].max() + pd.Timedelta(days=1)

    rfm = (
        sales.groupby("CustomerID")
        .agg(
            Recency=(
                "InvoiceDate",
                lambda x: (snapshot - x.max()).days
            ),
            Frequency=("InvoiceNo", "nunique"),
            Monetary=("GrossSales", "sum")
        )
        .reset_index()
    )

    if rfm.empty:
        rfm["Segment"] = pd.Series(dtype=str)
        return rfm

    rfm["R"] = np.ceil(
        rfm["Recency"].rank(
            pct=True, ascending=False
        ) * 5
    ).astype(int)

    rfm["F"] = np.ceil(
        rfm["Frequency"].rank(pct=True) * 5
    ).astype(int)

    rfm["M"] = np.ceil(
        rfm["Monetary"].rank(pct=True) * 5
    ).astype(int)

    conditions = [
        (rfm["R"] >= 4) & (rfm["F"] >= 4)
        & (rfm["M"] >= 4),

        (rfm["R"] <= 2) & (rfm["F"] >= 3),

        (rfm["R"] >= 4) & (rfm["Frequency"] == 1),

        (rfm["F"] >= 4),

        (rfm["R"] <= 2)
    ]

    segments = [
        "Champions",
        "At Risk",
        "New Customers",
        "Loyal Customers",
        "Inactive"
    ]

    rfm["Segment"] = np.select(
        conditions,
        segments,
        default="Regular Customers"
    )

    return rfm


# 9. COHORT RETENTION ANALYSIS
def cohort_analysis(df):
    sales = df[
        df["IsSale"] & df["CustomerID"].notna()
    ].copy()

    if sales.empty:
        return pd.DataFrame()

    sales["OrderMonth"] = (
        sales["InvoiceDate"].dt.to_period("M")
    )

    sales["CohortMonth"] = (
        sales.groupby("CustomerID")["OrderMonth"]
        .transform("min")
    )

    sales["CohortIndex"] = (
        (sales["OrderMonth"].dt.year
         - sales["CohortMonth"].dt.year) * 12
        + sales["OrderMonth"].dt.month
        - sales["CohortMonth"].dt.month
    )

    counts = (
        sales.groupby(
            ["CohortMonth", "CohortIndex"]
        )["CustomerID"]
        .nunique()
        .unstack()
    )

    retention = counts.div(counts[0], axis=0) * 100

    # Zero activity in observed months means zero retention.
    # Future, unobserved months remain missing.
    last_month = sales["OrderMonth"].max()

    for cohort in retention.index:
        observed = (
            (last_month.year - cohort.year) * 12
            + last_month.month - cohort.month
        )

        for month in range(observed + 1):
            if month not in retention.columns:
                retention[month] = np.nan

            if pd.isna(retention.loc[cohort, month]):
                retention.loc[cohort, month] = 0

    retention = retention.sort_index(axis=1)
    retention.index = retention.index.astype(str)

    return retention.round(1)


# 10. TRANSACTION OUTLIER DETECTION
def order_outliers(df):
    orders = (
        df[df["IsSale"]]
        .groupby("InvoiceNo")["GrossSales"]
        .sum()
        .reset_index(name="OrderValue")
    )

    q1 = orders["OrderValue"].quantile(0.25)
    q3 = orders["OrderValue"].quantile(0.75)

    iqr = q3 - q1
    upper = q3 + 1.5 * iqr

    orders["IsOutlier"] = orders["OrderValue"] > upper

    return orders, upper
