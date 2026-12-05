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

# PAGE CONFIGURATION

st.set_page_config(
    page_title="Beyond the Sale | Retail Intelligence",
    layout="wide",
    initial_sidebar_state="expanded"
)

NAVY = "#051C2C"
BLUE = "#003B70"
MID_BLUE = "#3378A8"
LIGHT_BLUE = "#A6C8E1"
GREY = "#64748B"
RED = "#B54B4B"
WHITE = "#FFFFFF"

PALETTE = [
    "#003B70", "#3378A8", "#74A9CF",
    "#9DAFC0", "#051C2C", "#4F728C",
    "#A6C8E1", "#526D82", "#176B87",
    "#829AB1", "#B54B4B"
]

# PROFESSIONAL DASHBOARD STYLING

css = """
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
    border-top: 3px solid #003B70;
    border-bottom: 1px solid #DCE3EA;
    padding: 18px 6px;
    border-radius: 0px;
}
[data-testid="stMetricValue"] {
    color: #003B70;
    font-size: 32px;
    font-weight: 650;
}
[data-testid="stMetricLabel"] {
    color: #475569;
    font-size: 13px;
}
h1, h2, h3 {
    color: #051C2C;
    letter-spacing: -0.5px;
}
.hero {
    font-family: Georgia, serif;
    font-size: 56px;
    color: #051C2C;
    letter-spacing: -2px;
    line-height: 1.15;
    margin-top: 18px;
}
.eyebrow {
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 2.5px;
    color: #003B70;
}
.subtitle {
    font-size: 18px;
    line-height: 1.6;
    color: #475569;
    max-width: 850px;
    margin: 14px 0 24px 0;
}
.top-rule {
    height: 4px;
    background: #003B70;
    margin-top: 14px;
}
.insight {
    background: #F3F6F9;
    border-left: 3px solid #003B70;
    padding: 18px 22px;
    margin: 14px 0 24px 0;
    color: #334155;
    line-height: 1.7;
    font-size: 14px;
}
.insight-label {
    color: #003B70;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 1.8px;
    margin-bottom: 8px;
}
</style>
"""

st.markdown(css, unsafe_allow_html=True)

# HELPER FUNCTIONS

def pct(value):
    return "N/A" if pd.isna(value) else f"{value:+.1f}%"


def billions(value):
    return "N/A" if pd.isna(value) else f"${value / 1000:,.1f}B"


def month_label(value):
    return pd.Timestamp(value).strftime("%B %Y")


def insight(message, label="ANALYTICAL TAKEAWAY"):
    html = (
        '<div class="insight">'
        f'<div class="insight-label">{label}</div>'
        f'{message}</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def section(number, title):
    st.markdown(
        f'<div class="eyebrow">SECTION {number}</div>',
        unsafe_allow_html=True
    )
    st.header(title)


def show_chart(fig, height=400):
    fig.update_layout(
        template="plotly_white",
        paper_bgcolor=WHITE,
        plot_bgcolor=WHITE,
        font=dict(
            family="Arial, sans-serif",
            color=NAVY,
            size=12
        ),
        title_font=dict(size=17, color=NAVY),
        title_x=0,
        height=height,
        margin=dict(l=20, r=40, t=90, b=45),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            x=0,
            font=dict(size=11)
        )
    )

    fig.update_xaxes(
        showgrid=False,
        automargin=True
    )

    fig.update_yaxes(
        gridcolor="#E2E8F0",
        automargin=True
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
        config={"displayModeBar": False}
    )


def growth_bar(df, column, title):
    fig = go.Figure(go.Bar(
        x=df["Date"],
        y=df[column],
        marker_color=[
            BLUE if v >= 0 else RED
            for v in df[column]
        ]
    ))

    fig.update_layout(
        title=title,
        yaxis_title="Growth (%)"
    )

    show_chart(fig)


# SIDEBAR AND CACHE REFRESH

st.sidebar.header("Retail Intelligence")
st.sidebar.caption("Analytical controls")

if st.sidebar.button("Refresh source data"):
    st.cache_data.clear()
    st.rerun()

st.sidebar.divider()

# HEADER

st.markdown(
    '<div class="eyebrow">'
    'MARKET INTELLIGENCE / UNITED STATES'
    '</div>'
    '<div class="top-rule"></div>'
    '<div class="hero">Beyond the Sale.</div>'
    '<div class="subtitle">'
    'U.S. retail performance and commercial intelligence. '
    'Exploring demand growth, sector resilience and '
    'inventory pressures through data-driven analysis.'
    '</div>',
    unsafe_allow_html=True
)

# DATA INGESTION

try:
    with st.spinner("Retrieving official economic data..."):
        raw, errors = load_data()
        data = prepare_data(raw)

except Exception as e:
    st.error(f"Data retrieval failed: {e}")
    st.info("Use Refresh source data to retry.")
    st.stop()

if data.empty:
    st.error("No observations are available.")
    st.stop()

if errors:
    with st.expander("Data availability notice"):
        st.warning(
            "Some series could not be retrieved. "
            "Available series are analyzed below."
        )

        for error in errors:
            st.write(error)

        st.write(
            "Configured building materials identifier:",
            SERIES.get(
                "Building materials and garden equipment"
            )
        )

available = data.dropna(subset=["Value"])

if available.empty:
    st.error("No valid numeric observations.")
    st.stop()

if TOTAL not in available["Series"].unique():
    st.error("The primary retail sales series is unavailable.")
    st.stop()

# FILTERS

min_year = int(available["Year"].min())
max_year = int(available["Year"].max())

if min_year == max_year:
    years = (min_year, max_year)
else:
    years = st.sidebar.slider(
        "Analysis period",
        min_value=min_year,
        max_value=max_year,
        value=(min(max(min_year, 2022), max_year), max_year)
    )

available_sectors = [
    name for name in SECTORS
    if name in available["Series"].unique()
]

selected_sectors = st.sidebar.multiselect(
    "Retail sectors",
    available_sectors,
    default=available_sectors
)

filtered = data[
    data["Year"].between(years[0], years[1])
].copy()

sector_data = filtered[
    filtered["Series"].isin(selected_sectors)
].copy()

st.sidebar.divider()

st.sidebar.subheader("Data provenance")

st.sidebar.markdown(
    "[U.S. Census Bureau](https://www.census.gov/retail/)"
)

st.sidebar.markdown(
    "[Federal Reserve Economic Data](https://fred.stlouisfed.org/)"
)

st.sidebar.write(
    f"{available['Series'].nunique()} of "
    f"{len(SERIES)} configured series available"
)

st.sidebar.caption(
    "Monthly economic data. Historical observations "
    "may be revised by the source."
)

# EXECUTIVE KPIS

kpis = executive_kpis(filtered)

retail = kpis["retail"]
inventory = kpis["inventory"]
ratio = kpis["ratio"]

if retail is None:
    st.warning("No retail sales data in the selected period.")
    st.stop()

st.caption(
    f"Analysis period: {years[0]}–{years[1]} | "
    f"Latest selected sales observation: "
    f"{month_label(retail['Date'])}"
)

a, b, c, d = st.columns(4)

a.metric(
    "Monthly retail & food services sales",
    billions(retail["Value"])
)

b.metric(
    "Year-over-year growth",
    pct(retail["YoY"])
)

c.metric(
    "Month-over-month growth",
    pct(retail["MoM"])
)

d.metric(
    "Inventory-to-sales ratio",
    f"{ratio['Value']:.2f}"
    if ratio is not None else "N/A"
)

if ratio is not None:
    st.caption(
        f"Sales reference: {month_label(retail['Date'])} | "
        f"Inventory ratio reference: "
        f"{month_label(ratio['Date'])}"
    )

st.divider()

# PREPARE ANALYTICAL DATA

snapshot, comparison_date = sector_snapshot(sector_data)
risk = growth_risk_matrix(sector_data)
inventory_gap = inventory_analysis(filtered)

retail_trend = filtered[
    filtered["Series"] == TOTAL
].sort_values("Date")

overview, sectors, inventory_tab, statistics, findings, methodology = st.tabs([
    "Executive Overview",
    "Sector Intelligence",
    "Inventory & Demand",
    "Statistical Analysis",
    "Strategic Findings",
    "Data & Methodology"
])

# SECTION 01: EXECUTIVE OVERVIEW

with overview:

    section("01", "The state of U.S. retail")

    st.write(
        "A macro-level assessment of retail demand, "
        "growth momentum and commercial performance."
    )

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=retail_trend["Date"],
        y=retail_trend["Value"] / 1000,
        name="Monthly sales",
        line=dict(color=BLUE, width=3)
    ))

    fig.add_trace(go.Scatter(
        x=retail_trend["Date"],
        y=retail_trend["Rolling3M"] / 1000,
        name="Three-month moving average",
        line=dict(
            color=LIGHT_BLUE,
            width=2,
            dash="dash"
        )
    ))

    fig.update_layout(
        title="U.S. retail and food services sales",
        yaxis_title="USD billions"
    )

    show_chart(fig, 430)

    insight(
        f"Monthly retail and food services sales reached "
        f"<b>{billions(retail['Value'])}</b> in "
        f"{month_label(retail['Date'])}, with nominal "
        f"annual growth of <b>{pct(retail['YoY'])}</b>."
    )

    left, right = st.columns(2)

    with left:
        growth_bar(
            retail_trend.dropna(subset=["YoY"]),
            "YoY",
            "Year-over-year sales growth"
        )

    with right:
        growth_bar(
            retail_trend.dropna(subset=["MoM"]),
            "MoM",
            "Month-over-month sales momentum"
        )

    if not snapshot.empty:

        chart_data = snapshot.sort_values("YoY")

        fig = go.Figure(go.Bar(
            x=chart_data["YoY"],
            y=chart_data["Series"],
            orientation="h",
            marker_color=[
                BLUE if v >= 0 else RED
                for v in chart_data["YoY"]
            ],
            text=[
                f"{v:+.1f}%"
                for v in chart_data["YoY"]
            ],
            textposition="outside",
            cliponaxis=False
        ))

        fig.update_layout(
            title=(
                "Sector growth comparison — "
                + month_label(comparison_date)
            ),
            xaxis_title="Year-over-year growth (%)"
        )

        show_chart(fig, 500)

    st.caption(
        "Source: U.S. Census Bureau via FRED. "
        "Sales are seasonally adjusted and nominal."
    )

# SECTION 02: SECTOR INTELLIGENCE

with sectors:

    section("02", "Where are the growth opportunities?")

    if snapshot.empty:

        st.info("Select sectors with sufficient historical data.")

    else:

        leader = snapshot.iloc[0]
        laggard = snapshot.iloc[-1]

        a, b, c = st.columns(3)

        a.metric("Leading sector growth", pct(leader["YoY"]))
        b.metric("Lowest sector growth", pct(laggard["YoY"]))
        c.metric(
            "Growth dispersion",
            f"{leader['YoY'] - laggard['YoY']:.1f} pp"
        )

        insight(
            f"<b>{leader['Series']}</b> leads the comparison "
            f"at {pct(leader['YoY'])}, while "
            f"<b>{laggard['Series']}</b> records "
            f"{pct(laggard['YoY'])}. "
            f"Reference month: {month_label(comparison_date)}."
        )

        st.caption(
            f"Comparison includes {len(snapshot)} of "
            f"{len(selected_sectors)} selected sectors."
        )

        indexed = indexed_growth(
            sector_data,
            selected_sectors
        )

        if not indexed.empty:

            fig = px.line(
                indexed,
                x="Date",
                y="Index",
                color="Series",
                color_discrete_sequence=PALETTE,
                title="Indexed sector performance"
            )

            fig.add_hline(
                y=100,
                line_dash="dot",
                line_color=GREY
            )

            fig.update_layout(
                yaxis_title="Common starting month = 100",
                legend_title=""
            )

            show_chart(fig, 520)

        plot_risk = risk.copy()

        if not plot_risk.empty:
            plot_risk = plot_risk[
                plot_risk["Value"] > 0
            ]

        if not plot_risk.empty:

            fig = px.scatter(
                plot_risk,
                x="Volatility12M",
                y="YoY",
                size="Value",
                color="GrowthProfile",
                hover_name="Series",
                size_max=45,
                color_discrete_map={
                    "Strong nominal growth": BLUE,
                    "Moderate growth": LIGHT_BLUE,
                    "Contracting": RED
                },
                title="Retail sector growth-risk matrix"
            )

            fig.add_hline(
                y=0,
                line_dash="dash",
                line_color=GREY
            )

            fig.add_vline(
                x=plot_risk["Volatility12M"].median(),
                line_dash="dot",
                line_color=GREY
            )

            fig.update_layout(
                xaxis_title="12-month growth volatility (%)",
                yaxis_title="Year-over-year growth (%)",
                legend_title=""
            )

            show_chart(fig, 460)

            st.caption(
                "Bubble size represents monthly sales. "
                "Volatility is descriptive, not a risk forecast."
            )

        st.subheader("Sector performance scorecard")

        scorecard = snapshot[[
            "Series", "Value", "YoY",
            "MoM", "Volatility12M"
        ]].copy()

        scorecard["Value"] /= 1000

        scorecard.columns = [
            "Retail sector",
            "Monthly sales ($B)",
            "YoY growth (%)",
            "MoM growth (%)",
            "12M volatility (%)"
        ]

        st.dataframe(
            scorecard.round(2),
            hide_index=True,
            use_container_width=True
        )

        st.download_button(
            "Download sector scorecard",
            scorecard.to_csv(index=False),
            "retail_sector_scorecard.csv",
            "text/csv"
        )

# SECTION 03: INVENTORY AND DEMAND

with inventory_tab:

    section("03", "Inventory pressures and demand")

    a, b = st.columns(2)

    a.metric(
        "Latest retail inventories",
        billions(inventory["Value"])
        if inventory is not None else "N/A"
    )

    b.metric(
        "Inventory annual growth",
        pct(inventory["YoY"])
        if inventory is not None else "N/A"
    )

    if inventory is not None:
        st.caption(
            "Inventory reference month: "
            + month_label(inventory["Date"])
        )

    inventory_trend = filtered[
        filtered["Series"] == INVENTORY
    ].dropna(subset=["Value"]).copy()

    if not inventory_trend.empty:

        inventory_trend["InventoryBillions"] = (
            inventory_trend["Value"] / 1000
        )

        fig = px.line(
            inventory_trend,
            x="Date",
            y="InventoryBillions",
            title="Total retail inventory levels",
            color_discrete_sequence=[BLUE]
        )

        fig.update_layout(yaxis_title="USD billions")

        show_chart(fig)

    ratio_trend = filtered[
        filtered["Series"] == RATIO
    ].dropna(subset=["Value"])

    if not ratio_trend.empty:

        fig = px.line(
            ratio_trend,
            x="Date",
            y="Value",
            title="Retail inventory-to-sales ratio",
            color_discrete_sequence=[BLUE]
        )

        fig.add_hline(
            y=ratio_trend["Value"].median(),
            line_dash="dot",
            line_color=GREY,
            annotation_text="Period median"
        )

        fig.update_layout(
            yaxis_title="Inventory-to-sales ratio"
        )

        show_chart(fig)

        insight(
            "A rising inventory-to-sales ratio may indicate "
            "inventory accumulation relative to sales. "
            "It may also reflect deliberate stocking decisions "
            "or changes in product mix."
        )

    if not inventory_gap.empty:

        fig = go.Figure()

        fig.add_trace(go.Scatter(
            x=inventory_gap["Date"],
            y=inventory_gap[INVENTORY],
            name="Inventory growth",
            line=dict(color=BLUE, width=3)
        ))

        fig.add_trace(go.Scatter(
            x=inventory_gap["Date"],
            y=inventory_gap[TOTAL],
            name="Retail and food services sales growth",
            line=dict(
                color=MID_BLUE,
                width=2,
                dash="dash"
            )
        ))

        fig.update_layout(
            title="Inventory growth versus sales growth",
            yaxis_title="Year-over-year growth (%)"
        )

        show_chart(fig)

        fig = go.Figure(go.Bar(
            x=inventory_gap["Date"],
            y=inventory_gap["GrowthGap"],
            marker_color=[
                RED if v > 0 else BLUE
                for v in inventory_gap["GrowthGap"]
            ]
        ))

        fig.update_layout(
            title="Inventory-demand growth gap",
            yaxis_title="Percentage points"
        )

        show_chart(fig)

        gap = inventory_gap.iloc[-1]

        insight(
            f"The inventory-demand growth gap was "
            f"<b>{gap['GrowthGap']:+.1f} percentage points</b> "
            f"in {month_label(gap['Date'])}."
        )

    else:
        st.info("Matched inventory and sales data unavailable.")

    st.caption(
        "Inventory and retail-plus-food-services sales "
        "have different industry coverage. The growth gap "
        "is directional, not a measure of excess stock or loss."
    )

# SECTION 04: STATISTICAL ANALYSIS

with statistics:

    section("04", "Understanding statistical patterns")

    st.subheader("Correlation across retail sectors")

    corr = (
        correlation_matrix(sector_data)
        if not sector_data.empty
        else pd.DataFrame()
    )

    if not corr.empty and corr.notna().any().any():

        fig = px.imshow(
            corr,
            text_auto=".2f",
            aspect="auto",
            zmin=-1,
            zmax=1,
            color_continuous_scale=[RED, WHITE, BLUE],
            title="Pearson correlation of monthly growth rates"
        )

        show_chart(fig, 560)

        insight(
            "Positive correlations indicate sectors that "
            "historically moved in similar directions. "
            "Correlation does not establish causation."
        )

    else:
        st.info("Insufficient data for correlation analysis.")

    pattern_series = st.selectbox(
        "Select series for statistical analysis",
        [TOTAL] + selected_sectors
    )

    seasonal = seasonal_patterns(
        filtered,
        pattern_series
    )

    if not seasonal.empty:

        seasonal.columns = [
            "Jan", "Feb", "Mar", "Apr",
            "May", "Jun", "Jul", "Aug",
            "Sep", "Oct", "Nov", "Dec"
        ]

        fig = px.imshow(
            seasonal,
            text_auto=".1f",
            aspect="auto",
            color_continuous_scale=[RED, WHITE, BLUE],
            color_continuous_midpoint=0,
            labels={"color": "Growth (%)"},
            title="Monthly growth by calendar period"
        )

        show_chart(fig, 400)

        st.caption(
            "The source series are seasonally adjusted. "
            "This chart shows remaining monthly variation, "
            "not raw seasonal demand."
        )

    anomaly_data = filtered[
        filtered["Series"] == pattern_series
    ].dropna(subset=["MoM"])

    anomalies = anomaly_data[
        anomaly_data["Anomaly"].fillna(False)
    ]

    if not anomaly_data.empty:

        fig = go.Figure()

        fig.add_trace(go.Scatter(
            x=anomaly_data["Date"],
            y=anomaly_data["MoM"],
            name="Monthly growth",
            mode="lines",
            line=dict(color=BLUE, width=2)
        ))

        fig.add_trace(go.Scatter(
            x=anomalies["Date"],
            y=anomalies["MoM"],
            name="Flagged observation",
            mode="markers",
            marker=dict(color=RED, size=10)
        ))

        fig.update_layout(
            title="Rolling Z-score anomaly detection",
            yaxis_title="Monthly growth (%)"
        )

        show_chart(fig)

        eligible = anomaly_data["ZScore"].notna().sum()

        insight(
            f"<b>{len(anomalies)}</b> of {eligible} eligible "
            "observations were flagged as unusual relative "
            "to the preceding 12 months."
        )

        st.caption(
            "Anomaly threshold: absolute Z-score of at least 2. "
            "Flagged observations are investigation signals."
        )

    distribution = sector_data.dropna(subset=["MoM"])

    if not distribution.empty:

        fig = px.box(
            distribution,
            x="MoM",
            y="Series",
            orientation="h",
            points="outliers",
            color_discrete_sequence=[BLUE],
            title="Distribution of monthly sector growth"
        )

        fig.update_layout(
            xaxis_title="Monthly growth (%)",
            yaxis_title=""
        )

        show_chart(fig, 510)

# SECTION 05: STRATEGIC FINDINGS

with findings:

    section("05", "From data to commercial decisions")

    st.subheader("01 — Monitor demand momentum")

    insight(
        f"Retail sales reached "
        f"<b>{billions(retail['Value'])}</b> in "
        f"{month_label(retail['Date'])}. "
        f"Annual nominal growth was {pct(retail['YoY'])}, "
        f"and monthly growth was {pct(retail['MoM'])}.",
        label="EVIDENCE"
    )

    st.write(
        "**Management implication:** Monitor annual and "
        "monthly growth together to distinguish longer-term "
        "performance from short-term changes."
    )

    st.divider()

    st.subheader("02 — Prioritize sector opportunities")

    if not snapshot.empty:

        leader = snapshot.iloc[0]
        laggard = snapshot.iloc[-1]

        insight(
            f"{leader['Series']} leads at "
            f"<b>{pct(leader['YoY'])}</b>, compared with "
            f"{pct(laggard['YoY'])} for "
            f"{laggard['Series']}.",
            label="EVIDENCE"
        )

        st.write(
            "**Management implication:** Investigate sector "
            "growth drivers alongside profitability, "
            "market share and inflation-adjusted demand "
            "before allocating resources."
        )

    else:
        st.info("Comparable sector data unavailable.")

    st.divider()

    st.subheader("03 — Evaluate inventory exposure")

    if not inventory_gap.empty:

        gap = inventory_gap.iloc[-1]

        insight(
            f"The latest matched inventory-demand growth "
            f"gap is <b>{gap['GrowthGap']:+.1f} pp</b> "
            f"for {month_label(gap['Date'])}.",
            label="EVIDENCE"
        )

        st.write(
            "**Management implication:** Review inventory "
            "turnover, demand forecasts and working capital "
            "before changing replenishment policies."
        )

    else:
        st.info("Matched inventory data unavailable.")

    st.divider()

    st.subheader("04 — Build an early-warning framework")

    if not risk.empty:

        volatile = risk.sort_values(
            "Volatility12M",
            ascending=False
        ).iloc[0]

        insight(
            f"{volatile['Series']} exhibits the highest "
            "recent monthly growth volatility among "
            "comparable sectors, at "
            f"<b>{volatile['Volatility12M']:.2f}%</b>.",
            label="EVIDENCE"
        )

    st.write(
        "**Management implication:** Combine volatility "
        "monitoring and anomaly detection with external "
        "economic indicators to investigate emerging risks."
    )

    st.subheader("Executive monitoring framework")

    monitoring = pd.DataFrame({
        "Indicator": [
            "Retail sales growth",
            "Sector growth dispersion",
            "Inventory-to-sales ratio",
            "Inventory-demand growth gap",
            "Growth volatility",
            "Statistical anomalies"
        ],
        "Frequency": ["Monthly"] * 6,
        "Suggested owner": [
            "Commercial Strategy",
            "Market Intelligence",
            "Supply Chain",
            "Finance / Operations",
            "Risk Analytics",
            "Data Analytics"
        ]
    })

    st.dataframe(
        monitoring,
        hide_index=True,
        use_container_width=True
    )

    st.caption(
        "Recommendations are proposed management actions, "
        "not verified intervention outcomes."
    )

# SECTION 06: DATA AND METHODOLOGY

with methodology:

    section("06", "Research methodology and reproducibility")

    st.markdown(
        "### Research objective\n"
        "Assess U.S. retail performance through demand "
        "trends, sector benchmarking, inventory indicators "
        "and statistical analysis.\n\n"
        "### Analytical pipeline\n"
        "1. Retrieve official monthly economic series.\n"
        "2. Validate and clean source observations.\n"
        "3. Standardize dates and remove duplicate records.\n"
        "4. Engineer growth and volatility features.\n"
        "5. Benchmark sectors using comparable periods.\n"
        "6. Conduct correlation and anomaly analysis.\n"
        "7. Translate findings into management implications."
    )

    st.subheader("Data quality audit")

    audit = data_quality(raw, data)

    cols = st.columns(3)

    for i, (label, value) in enumerate(audit.items()):
        cols[i % 3].metric(label, f"{value:,}")

    st.subheader("Source coverage and freshness")

    st.dataframe(
        source_coverage(data),
        hide_index=True,
        use_container_width=True
    )

    st.subheader("Source configuration")

    source_status = pd.DataFrame([
        {
            "Economic series": name,
            "FRED identifier": series_id,
            "Status": (
                "Available"
                if name in available["Series"].unique()
                else "Unavailable"
            )
        }
        for name, series_id in SERIES.items()
    ])

    st.dataframe(
        source_status,
        hide_index=True,
        use_container_width=True
    )

    st.subheader("Data dictionary")

    dictionary = pd.DataFrame({
        "Metric": [
            "MoM growth",
            "YoY growth",
            "Rolling average",
            "Indexed performance",
            "Growth volatility",
            "Inventory-demand gap",
            "Z-score",
            "Pearson correlation"
        ],
        "Definition": [
            "(Current / previous month - 1) × 100",
            "(Current / same month last year - 1) × 100",
            "Mean of the latest three monthly observations",
            "Value relative to common starting month = 100",
            "12-month standard deviation of monthly growth",
            "Inventory YoY growth minus sales YoY growth",
            "Deviation from previous 12-month growth mean",
            "Linear association between monthly growth rates"
        ]
    })

    st.dataframe(
        dictionary,
        hide_index=True,
        use_container_width=True
    )

    st.subheader("Research limitations")

    limitations = [
        "Sales are nominal and not adjusted for inflation.",
        "Aggregated data cannot measure customer-level behavior.",
        "Profitability and actual revenue losses are unavailable.",
        "Economic data may be revised after publication.",
        "Latest observation dates may differ across series.",
        "Inventory and sales have different industry coverage.",
        "Volatility is descriptive, not predictive.",
        "Correlation does not establish causation.",
        "Growth categories are heuristic classifications.",
        "Unavailable series are excluded from calculations.",
        "Growth calculations may use pre-filter observations."
    ]

    for limitation in limitations:
        st.markdown(f"- {limitation}")

    st.subheader("Official source references")

    for name, series_id in SERIES.items():
        st.markdown(
            f"[{name} — {series_id}]"
            f"(https://fred.stlouisfed.org/series/{series_id})"
        )

    st.subheader("Explore the analytical dataset")

    st.dataframe(
        filtered.sort_values(
            ["Date", "Series"],
            ascending=[False, True]
        ).head(500),
        hide_index=True,
        use_container_width=True
    )

    st.download_button(
        "Download analytical dataset",
        filtered.to_csv(index=False),
        "us_retail_intelligence.csv",
        "text/csv"
    )

# FOOTER

st.divider()

st.markdown(
    '<div class="eyebrow">'
    'BEYOND THE SALE / INDEPENDENT ANALYTICS RESEARCH'
    '</div>',
    unsafe_allow_html=True
)

st.caption(
    "Built with Python, Pandas, NumPy, Plotly and Streamlit. "
    "Data: U.S. Census Bureau via FRED. "
    "Independent educational and portfolio project."
)

# END OF APP.PY
