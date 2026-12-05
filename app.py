import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

from analysis import (
    load_data,
    clean_data,
    data_quality,
    calculate_kpis,
    monthly_performance,
    product_performance,
    customer_pareto,
    rfm_analysis,
    cohort_analysis,
    order_outliers
)

# PAGE CONFIGURATION
st.set_page_config(
    page_title="The Revenue Leak",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

TEAL = "#2DD4BF"
CORAL = "#FB7185"
GOLD = "#FBBF24"
BLUE = "#60A5FA"
COLORS = [TEAL, BLUE, GOLD, CORAL, "#A78BFA", "#94A3B8"]

# CUSTOM STYLING
st.markdown("""
<style>
.stApp {
    background-color: #0B1120;
    color: #F1F5F9;
}
.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1500px;
}
[data-testid="stMetric"] {
    background: #152033;
    border: 1px solid #26354B;
    padding: 20px;
    border-radius: 12px;
}
[data-testid="stMetricValue"] {
    color: #2DD4BF;
    font-size: 30px;
}
[data-testid="stSidebar"] {
    background-color: #111B2D;
}
h1, h2, h3 {
    letter-spacing: -0.7px;
}
.eyebrow {
    color: #2DD4BF;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 3px;
}
.hero-title {
    font-size: 52px;
    font-weight: 800;
    line-height: 1.2;
    color: #F8FAFC;
}
.hero-subtitle {
    font-size: 17px;
    color: #94A3B8;
    max-width: 850px;
    margin-bottom: 25px;
}
.insight {
    background: #142338;
    border-left: 3px solid #2DD4BF;
    padding: 16px 20px;
    border-radius: 6px;
    margin: 12px 0 20px;
    color: #CBD5E1;
    line-height: 1.6;
}
.section-label {
    color: #94A3B8;
    font-size: 12px;
    letter-spacing: 2px;
    font-weight: 600;
}
</style>
""", unsafe_allow_html=True)


def money(value):
    if abs(value) >= 1_000_000:
        return f"£{value / 1_000_000:,.2f}M"
    if abs(value) >= 1_000:
        return f"£{value / 1_000:,.1f}K"
    return f"£{value:,.2f}"


def style_chart(fig, height=380):
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#0B1120",
        plot_bgcolor="#111B2D",
        font=dict(color="#CBD5E1", size=12),
        height=height,
        margin=dict(l=20, r=20, t=55, b=30),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            x=0
        ),
        hoverlabel=dict(
            bgcolor="#1E293B",
            font_color="#FFFFFF"
        )
    )
    fig.update_xaxes(gridcolor="#243247")
    fig.update_yaxes(gridcolor="#243247")
    return fig


def insight(message):
    st.markdown(
        f'<div class="insight">{message}</div>',
        unsafe_allow_html=True
    )


def section(number, title):
    st.markdown(
        f'<div class="section-label">ANALYSIS / {number}</div>',
        unsafe_allow_html=True
    )
    st.header(title)


# HEADER
st.markdown(
    '<div class="eyebrow">COMMERCIAL INTELLIGENCE • RETAIL ANALYTICS</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="hero-title">The Revenue Leak.</div>',
    unsafe_allow_html=True
)

st.markdown(
    """
    <div class="hero-subtitle">
    Understanding what happens beyond the sale.
    An exploratory analysis of revenue leakage, customer
    behavior and commercial performance using real-world
    retail transaction data.
    </div>
    """,
    unsafe_allow_html=True
)

# LOAD DATA
try:
    with st.spinner(
        "Loading and preparing retail transaction data..."
    ):
        raw = load_data()
        data = clean_data(raw)
except Exception as e:
    st.error(f"Unable to load the dataset: {e}")
    st.stop()

# SIDEBAR FILTERS
st.sidebar.markdown("## Revenue Intelligence")
st.sidebar.caption("Interactive analytical controls")

countries = sorted(data["Country"].dropna().unique())

selected_countries = st.sidebar.multiselect(
    "Market / Country",
    countries,
    default=[]
)

min_date = data["InvoiceDate"].min().date()
max_date = data["InvoiceDate"].max().date()

date_range = st.sidebar.date_input(
    "Transaction period",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

if len(date_range) != 2:
    st.info("Please select a start and end date.")
    st.stop()

start_date, end_date = date_range

filtered = data[
    (data["InvoiceDate"] >= pd.Timestamp(start_date))
    & (
        data["InvoiceDate"]
        < pd.Timestamp(end_date) + pd.Timedelta(days=1)
    )
].copy()

if selected_countries:
    filtered = filtered[
        filtered["Country"].isin(selected_countries)
    ]

st.sidebar.divider()
st.sidebar.metric("Filtered records", f"{len(filtered):,}")
st.sidebar.caption(
    "Leave the country filter empty to include all markets."
)

st.sidebar.markdown("### Data source")
st.sidebar.markdown(
    "[UCI Online Retail Dataset]"
    "(https://archive.ics.uci.edu/dataset/352/online+retail)"
)
st.sidebar.caption(
    "Historical UK-based online retail transactions, 2010–2011."
)

if filtered.empty:
    st.warning("No transactions match the selected filters.")
    st.stop()

kpi = calculate_kpis(filtered)

# EXECUTIVE KPIS
st.caption(
    f"{len(filtered):,} analyzed transaction lines  |  "
    f"{filtered['Country'].nunique()} markets  |  "
    f"{start_date} to {end_date}"
)

a, b, c, d = st.columns(4)

a.metric("Gross Sales", money(kpi["gross_sales"]))
b.metric("Cancellation Value", money(kpi["cancellation_value"]))
c.metric("Net Transaction Value", money(kpi["net_revenue"]))
d.metric("Cancellation-to-Sales", f"{kpi['cancellation_rate']:.2f}%")

a, b, c, d = st.columns(4)

a.metric("Sales Orders", f"{kpi['orders']:,}")
b.metric("Identified Customers", f"{kpi['customers']:,}")
c.metric("Average Order Value", money(kpi["average_order_value"]))
d.metric("Repeat Customer Rate", f"{kpi['repeat_rate']:.1f}%")

st.divider()

# NAVIGATION
overview, leakage, customers, quality, findings = st.tabs([
    "01 · Commercial Overview",
    "02 · Revenue Leakage",
    "03 · Customer Intelligence",
    "04 · Data & Methodology",
    "05 · Executive Findings"
])

# ANALYTICAL TABLES
monthly = monthly_performance(filtered)
products = product_performance(filtered)
pareto = customer_pareto(filtered)
rfm = rfm_analysis(filtered)
retention = cohort_analysis(filtered)
orders, outlier_threshold = order_outliers(filtered)

# TAB 1: COMMERCIAL OVERVIEW
with overview:
    section("01", "Commercial performance")

    st.markdown(
        "How does transaction value evolve over time, "
        "and which markets drive commercial performance?"
    )

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=monthly["Month"],
        y=monthly["GrossSales"],
        name="Gross sales",
        line=dict(color=TEAL, width=3),
        fill="tozeroy",
        fillcolor="rgba(45,212,191,0.08)"
    ))

    fig.add_trace(go.Scatter(
        x=monthly["Month"],
        y=monthly["NetRevenue"],
        name="Net transaction value",
        line=dict(color=BLUE, width=2, dash="dash")
    ))

    fig.update_layout(
        title="Monthly commercial performance",
        yaxis_title="Transaction value (£)"
    )

    st.plotly_chart(
        style_chart(fig, 420),
        use_container_width=True
    )

    peak = monthly.loc[monthly["GrossSales"].idxmax()]

    insight(
        f"<b>Revenue pattern:</b> {peak['Month']} recorded "
        f"the highest gross sales within the selected period "
        f"at {money(peak['GrossSales'])}. "
        "Partial months should not be compared directly "
        "with complete months."
    )

    left, right = st.columns(2)

    with left:
        market = (
            filtered.groupby("Country", as_index=False)
            ["GrossSales"].sum()
            .nlargest(10, "GrossSales")
            .sort_values("GrossSales")
        )

        fig = px.bar(
            market,
            x="GrossSales",
            y="Country",
            orientation="h",
            title="Top 10 markets by gross sales",
            color_discrete_sequence=[TEAL]
        )

        fig.update_layout(
            xaxis_title="Gross sales (£)",
            yaxis_title=""
        )

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

    with right:
        best_products = (
            products.nlargest(10, "GrossSales")
            .sort_values("GrossSales")
        )

        fig = px.bar(
            best_products,
            x="GrossSales",
            y="Description",
            orientation="h",
            title="Top 10 transaction items by sales",
            color_discrete_sequence=[BLUE]
        )

        fig.update_layout(
            xaxis_title="Gross sales (£)",
            yaxis_title=""
        )

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

    st.subheader("When does purchasing activity peak?")

    sales = filtered[filtered["IsSale"]]

    day_order = [
        "Monday", "Tuesday", "Wednesday",
        "Thursday", "Friday", "Saturday", "Sunday"
    ]

    activity = (
        sales.groupby(["Day", "Hour"])["InvoiceNo"]
        .nunique()
        .unstack(fill_value=0)
        .reindex(day_order, fill_value=0)
    )

    if not activity.empty:
        fig = px.imshow(
            activity,
            aspect="auto",
            color_continuous_scale=[
                "#111B2D", "#0F766E", "#2DD4BF"
            ],
            labels=dict(
                x="Hour of day",
                y="Day",
                color="Orders"
            ),
            title="Purchasing activity by day and hour"
        )

        st.plotly_chart(
            style_chart(fig, 370),
            use_container_width=True
        )

    st.caption(
        "Activity reflects recorded sales invoices, "
        "not website traffic or conversion rates."
    )

# TAB 2: REVENUE LEAKAGE
with leakage:
    section("02", "Where is transaction value being lost?")

    st.markdown(
        "Quantifying recorded cancellations and identifying "
        "the transaction items associated with the largest reversals."
    )

    left, right = st.columns(2)

    with left:
        fig = go.Figure(go.Waterfall(
            measure=["absolute", "relative", "total"],
            x=[
                "Gross sales",
                "Cancellations",
                "Net value"
            ],
            y=[
                kpi["gross_sales"],
                -kpi["cancellation_value"],
                0
            ],
            increasing=dict(marker_color=TEAL),
            decreasing=dict(marker_color=CORAL),
            totals=dict(marker_color=BLUE),
            text=[
                money(kpi["gross_sales"]),
                "-" + money(kpi["cancellation_value"]),
                money(kpi["net_revenue"])
            ],
            textposition="outside",
            connector=dict(line=dict(color="#64748B"))
        ))

        fig.update_layout(
            title="Gross-to-net transaction value",
            yaxis_title="Value (£)"
        )

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

    with right:
        fig = px.bar(
            monthly,
            x="Month",
            y="CancellationRate",
            title="Monthly cancellation-to-sales ratio",
            color_discrete_sequence=[CORAL]
        )

        fig.update_layout(
            yaxis_title="Cancellation value / sales (%)",
            xaxis_title=""
        )

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

    insight(
        f"<b>Commercial exposure:</b> Recorded cancellations "
        f"total {money(kpi['cancellation_value'])}, equivalent "
        f"to {kpi['cancellation_rate']:.2f}% of gross sales "
        "in the selected period. This is a value-based ratio, "
        "not the percentage of orders cancelled."
    )

    top_cancelled = (
        products[products["CancellationValue"] > 0]
        .head(15)
        .sort_values("CancellationValue")
    )

    fig = px.bar(
        top_cancelled,
        x="CancellationValue",
        y="Description",
        orientation="h",
        title="Transaction items with the highest cancellation value",
        color_discrete_sequence=[CORAL],
        hover_data=["StockCode", "GrossSales", "CancellationRate"]
    )

    fig.update_layout(
        xaxis_title="Cancellation value (£)",
        yaxis_title=""
    )

    st.plotly_chart(
        style_chart(fig, 520),
        use_container_width=True
    )

    if not top_cancelled.empty:
        top_item = products.iloc[0]

        insight(
            f"<b>Investigation priority:</b> Stock code "
            f"{top_item['StockCode']} accounts for "
            f"{money(top_item['CancellationValue'])} "
            "in recorded cancellations. Investigate transaction "
            "reversals, fulfillment issues and accounting adjustments "
            "before attributing the value to a specific cause."
        )

    st.subheader("Detailed cancellation analysis")

    st.dataframe(
        products.head(30),
        use_container_width=True,
        hide_index=True,
        column_config={
            "GrossSales": st.column_config.NumberColumn(
                format="£%.2f"
            ),
            "CancellationValue": st.column_config.NumberColumn(
                format="£%.2f"
            ),
            "NetRevenue": st.column_config.NumberColumn(
                format="£%.2f"
            ),
            "CancellationRate": st.column_config.NumberColumn(
                format="%.2f%%"
            )
        }
    )

    st.download_button(
        "Download transaction item analysis",
        products.to_csv(index=False),
        "product_performance.csv",
        "text/csv"
    )

# TAB 3: CUSTOMER INTELLIGENCE
with customers:
    section("03", "Customer behavior and retention")

    st.caption(
        "Customer analysis excludes transactions without "
        "a valid customer ID."
    )

    if pareto.empty:
        st.warning(
            "No identified purchasing customers "
            "in the selected period."
        )

    else:
        top_count = max(
            1, int(np.ceil(len(pareto) * 0.20))
        )

        top_share = pareto.iloc[
            top_count - 1
        ]["CumulativeRevenuePct"]

        fig = go.Figure()

        fig.add_trace(go.Scatter(
            x=pareto["CustomerPct"],
            y=pareto["CumulativeRevenuePct"],
            fill="tozeroy",
            fillcolor="rgba(45,212,191,0.10)",
            line=dict(color=TEAL, width=3),
            name="Observed concentration"
        ))

        fig.add_trace(go.Scatter(
            x=[0, 100],
            y=[0, 100],
            line=dict(color="#64748B", dash="dash"),
            name="Equal distribution"
        ))

        fig.add_vline(
            x=20,
            line_dash="dot",
            line_color=GOLD
        )

        fig.update_layout(
            title="Pareto analysis: customer revenue concentration",
            xaxis_title="Cumulative share of customers (%)",
            yaxis_title="Cumulative share of gross sales (%)"
        )

        st.plotly_chart(
            style_chart(fig, 410),
            use_container_width=True
        )

        insight(
            f"<b>Customer concentration:</b> The top approximately "
            f"20% of identified customers account for "
            f"{top_share:.1f}% of identified-customer gross sales. "
            "This measures revenue dependency, not customer profitability."
        )

        st.subheader("RFM customer segmentation")

        st.markdown(
            "Customers are grouped using recency, frequency "
            "and monetary value to identify potential "
            "retention and engagement opportunities."
        )

        segments = (
            rfm.groupby("Segment", as_index=False)
            .agg(
                Customers=("CustomerID", "count"),
                Revenue=("Monetary", "sum")
            )
        )

        left, right = st.columns(2)

        with left:
            fig = px.pie(
                segments,
                names="Segment",
                values="Customers",
                hole=0.65,
                title="Customer segment composition",
                color_discrete_sequence=COLORS
            )

            st.plotly_chart(
                style_chart(fig),
                use_container_width=True
            )

        with right:
            fig = px.bar(
                segments.sort_values("Revenue"),
                x="Revenue",
                y="Segment",
                orientation="h",
                title="Gross sales by customer segment",
                color_discrete_sequence=[TEAL]
            )

            st.plotly_chart(
                style_chart(fig),
                use_container_width=True
            )

        fig = px.scatter(
            rfm,
            x="Recency",
            y="Monetary",
            color="Segment",
            size="Frequency",
            size_max=22,
            log_y=True,
            opacity=0.65,
            color_discrete_sequence=COLORS,
            title="Customer value versus purchasing recency",
            hover_data=["CustomerID", "Frequency"]
        )

        fig.update_layout(
            xaxis_title="Days since last purchase",
            yaxis_title="Gross customer sales (£, log scale)"
        )

        st.plotly_chart(
            style_chart(fig, 440),
            use_container_width=True
        )

        at_risk = rfm[rfm["Segment"] == "At Risk"]

        insight(
            f"<b>Retention opportunity:</b> "
            f"{len(at_risk):,} customers fall into the "
            f"rule-based At Risk segment, representing "
            f"{money(at_risk['Monetary'].sum())} in historical "
            "gross sales. This is a prioritization signal, "
            "not a prediction of future churn."
        )

        st.subheader("Monthly cohort retention")

        if not retention.empty:
            fig = px.imshow(
                retention,
                text_auto=".1f",
                aspect="auto",
                zmin=0,
                zmax=100,
                color_continuous_scale=[
                    "#111B2D", "#0F766E", "#2DD4BF"
                ],
                labels=dict(
                    x="Months since first observed purchase",
                    y="First observed purchase month",
                    color="Retention (%)"
                ),
                title="Customer cohort retention matrix"
            )

            st.plotly_chart(
                style_chart(fig, 480),
                use_container_width=True
            )

        st.caption(
            "Cohorts use the first purchase observed within "
            "the selected period. Blank cells represent "
            "unobserved future months. Partial months and "
            "earlier purchases outside the dataset can affect retention."
        )

        st.download_button(
            "Download customer segmentation",
            rfm.to_csv(index=False),
            "customer_segments.csv",
            "text/csv"
        )

# TAB 4: DATA AND METHODOLOGY
with quality:
    section("04", "Data quality and analytical methodology")

    audit = data_quality(raw, data)

    cols = st.columns(3)

    for i, (label, value) in enumerate(audit.items()):
        cols[i % 3].metric(label, f"{value:,}")

    st.markdown("### Missing-value assessment")

    missing = (
        raw.isna().sum()
        .reset_index()
        .rename(columns={
            "index": "Field",
            0: "MissingRecords"
        })
    )

    missing["MissingPct"] = (
        missing["MissingRecords"] / len(raw) * 100
    )

    fig = px.bar(
        missing,
        x="Field",
        y="MissingPct",
        title="Missing values in the original dataset",
        color_discrete_sequence=[GOLD]
    )

    fig.update_layout(yaxis_title="Missing records (%)")

    st.plotly_chart(
        style_chart(fig, 330),
        use_container_width=True
    )

    st.subheader("Order value distribution and outliers")

    if not orders.empty:
        fig = px.box(
            orders,
            x="OrderValue",
            log_x=True,
            points="outliers",
            color_discrete_sequence=[TEAL],
            title="Sales order value distribution (log scale)"
        )

        st.plotly_chart(
            style_chart(fig, 280),
            use_container_width=True
        )

        outlier_count = int(orders["IsOutlier"].sum())

        insight(
            f"<b>Outlier assessment:</b> {outlier_count:,} "
            f"sales orders exceed the upper IQR threshold "
            f"of {money(outlier_threshold)}. "
            "These orders are retained because unusually "
            "large purchases may be legitimate wholesale activity."
        )

    st.markdown("""
    ### Analytical definitions

    | Metric | Definition |
    |---|---|
    | Gross sales | Positive quantity × positive unit price for sales |
    | Cancellation value | Absolute value of negative-quantity cancellation invoices |
    | Net transaction value | Gross sales minus cancellation value |
    | Cancellation-to-sales ratio | Cancellation value divided by gross sales |
    | Repeat customer rate | Share of identified purchasing customers with multiple sales invoices |
    | Recency | Days since last purchase relative to the analysis snapshot |
    | Frequency | Number of distinct sales invoices |
    | Monetary | Total gross customer sales |
    | Cohort retention | Share of a first-observed-purchase cohort purchasing in a subsequent month |
    | Outliers | Order values above Q3 + 1.5 × IQR |

    ### Data preparation

    - Parsed invoice dates and numeric transaction fields.
    - Excluded invalid and non-positive unit prices.
    - Separated sales from recorded cancellation invoices.
    - Retained missing customer IDs for commercial analysis.
    - Excluded missing customer IDs from customer analysis.
    - Audited exact duplicate rows without automatically deleting them.
    - Engineered transaction value, month, day and hour features.

    ### Limitations

    - The dataset is historical and represents one retailer.
    - Cancellation records do not reveal the reason for reversal.
    - Transaction value is not audited revenue or profit.
    - Some stock codes may represent charges or adjustments rather than merchandise.
    - RFM segments are heuristic and depend on the selected period.
    - First observed purchases are not necessarily first-ever purchases.
    - Descriptive associations do not establish causality.
    - The final month in the original dataset is incomplete.
    """)

    st.subheader("Explore the cleaned data")

    st.dataframe(
        filtered.head(1000),
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "Download filtered dataset",
        filtered.to_csv(index=False),
        "retail_cleaned_data.csv",
        "text/csv"
    )

# TAB 5: EXECUTIVE FINDINGS
with findings:
    section("05", "Executive findings")

    st.markdown(
        "A decision-oriented summary of the analytical "
        "results for the currently selected filters."
    )

    st.subheader("01 — Protect transaction value")

    insight(
        f"Recorded cancellations represent "
        f"<b>{money(kpi['cancellation_value'])}</b> "
        f"or {kpi['cancellation_rate']:.2f}% of gross sales."
    )

    st.markdown(
        "**Recommended action:** Establish a weekly "
        "cancellation-value monitoring process and investigate "
        "high-value reversal categories before implementing "
        "operational changes."
    )

    st.divider()
    st.subheader("02 — Understand revenue concentration")

    if not pareto.empty:
        insight(
            f"The top approximately 20% of identified customers "
            f"generate <b>{top_share:.1f}%</b> of their group's "
            "gross sales."
        )

        st.markdown(
            "**Recommended action:** Prioritize high-value "
            "customer relationships while evaluating opportunities "
            "to diversify the customer revenue base."
        )

    else:
        st.info("Insufficient identified customer data.")

    st.divider()
    st.subheader("03 — Strengthen customer retention")

    insight(
        f"The observed repeat customer rate is "
        f"<b>{kpi['repeat_rate']:.1f}%</b>."
    )

    st.markdown(
        "**Recommended action:** Use cohort analysis and "
        "RFM segmentation to design targeted engagement "
        "experiments. Measure incremental repeat purchasing "
        "against a comparison group."
    )

    st.divider()
    st.subheader("04 — Improve analytical visibility")

    missing_ids = int(filtered["CustomerID"].isna().sum())
    missing_pct = missing_ids / len(filtered) * 100

    insight(
        f"<b>{missing_pct:.1f}%</b> of selected transaction "
        "lines lack a customer identifier."
    )

    st.markdown(
        "**Recommended action:** Improve customer identification "
        "and transaction data capture to support more reliable "
        "retention and customer-level reporting."
    )

    st.divider()

    st.markdown("""
    ### Proposed monitoring framework

    | KPI | Review frequency | Suggested owner |
    |---|---|---|
    | Cancellation-to-sales ratio | Weekly | Commercial Operations |
    | High-value transaction reversals | Weekly | Finance / Operations |
    | Repeat customer rate | Monthly | CRM / Marketing |
    | Customer concentration | Monthly | Commercial Strategy |
    | Customer ID completeness | Weekly | Data Operations |

    These recommendations are analytical hypotheses and
    proposed business actions, not verified intervention outcomes.
    """)

# FOOTER
st.divider()

st.markdown(
    """
    **THE REVENUE LEAK** · Independent Data Analytics Project

    Built with Python, Pandas, NumPy, Plotly and Streamlit.

    Dataset: Chen, D. (2015). Online Retail.
    UCI Machine Learning Repository.
    [Dataset and attribution](https://doi.org/10.24432/C5BW33).
    CC BY 4.0.
    """
)
