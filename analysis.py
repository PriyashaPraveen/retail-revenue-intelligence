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
    "#A6C8E1",
    "#526D82",
    "#829AB1",
    "#176B87",
    "#B54B4B"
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
    font-weight: 500;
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
    margin-top: 14px;
    margin-bottom: 24px;
}

.top-rule {
    height: 4px;
    background: #003B70;
    margin-top: 14px;
}

.insight {
    background-color: #F3F6F9;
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

.section-number {
    color: #003B70;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 2px;
    margin-top: 15px;
}

.source-note {
    color: #64748B;
    font-size: 11px;
    line-height: 1.5;
}

[data-baseweb="tab-list"] {
    gap: 15px;
}

[data-baseweb="tab"] {
    font-size: 13px;
    font-weight: 500;
}

</style>
""", unsafe_allow_html=True)


# =========================================================
# FORMATTING UTILITIES
# =========================================================

def pct(value):
    if pd.isna(value):
        return "N/A"
    return f"{value:+.1f}%"


def billions(value):
    if pd.isna(value):
        return "N/A"
    return f"${value / 1000:,.1f}B"


def number(value):
    if pd.isna(value):
        return "N/A"
    return f"{value:,.2f}"


def month_label(value):
    return pd.Timestamp(value).strftime("%B %Y")


def insight(message, label="ANALYTICAL TAKEAWAY"):
    st.markdown(
        f"""
        <div class="insight">
            <div class="insight-label">{label}</div>
            {message}
        </div>
        """,
        unsafe_allow_html=True
    )


def section(number, title):
    st.markdown(
        f'<div class="section-number">SECTION {number}</div>',
        unsafe_allow_html=True
    )
    st.header(title)


def source_note(message):
    st.markdown(
        f'<div class="source-note">{message}</div>',
        unsafe_allow_html=True
    )


def style_chart(fig, height=390):
    fig.update_layout(
        template="plotly_white",
        paper_bgcolor=WHITE,
        plot_bgcolor=WHITE,
        font=dict(
            family="Arial, sans-serif",
            color=NAVY,
            size=12
        ),
        title_font=dict(
            size=17,
            color=NAVY
        ),
        title_x=0,
        height=height,
        margin=dict(
            l=20, r=40, t=90, b=45
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            x=0,
            font=dict(size=11)
        ),
        hoverlabel=dict(
            bgcolor=WHITE,
            font_color=NAVY
        )
    )

    fig.update_xaxes(
        showgrid=False,
        linecolor=LIGHT_GREY,
        zerolinecolor=LIGHT_GREY,
        automargin=True
    )

    fig.update_yaxes(
        gridcolor=LIGHT_GREY,
        zerolinecolor=GREY,
        automargin=True
    )

    return fig


def show_chart(fig, height=390):
    st.plotly_chart(
        style_chart(fig, height),
        use_container_width=True,
        config={"displayModeBar": False}
    )


# =========================================================
# SIDEBAR — CACHE REFRESH
# =========================================================

st.sidebar.markdown("## Retail Intelligence")
st.sidebar.caption("Analytical controls")

if st.sidebar.button(
    "Refresh source data",
    use_container_width=True
):
    st.cache_data.clear()
    st.rerun()

st.sidebar.caption(
    "Refresh retrieves the latest available source data."
)

st.sidebar.divider()


# =========================================================
# HEADER
# =========================================================

st.markdown(
    """
    <div class="eyebrow">
        MARKET INTELLIGENCE / UNITED STATES
    </div>
    <div class="top-rule"></div>
    <div class="hero">Beyond the Sale.</div>
    <div class="subtitle">
        U.S. retail performance and commercial intelligence.
        Exploring demand growth, sector resilience and inventory
        pressures through data-driven analysis.
    </div>
    """,
    unsafe_allow_html=True
)


# =========================================================
# DATA INGESTION
# =========================================================

try:
    with st.spinner(
        "Retrieving official retail economic data..."
    ):
        raw, errors = load_data()
        data = prepare_data(raw)

except Exception as e:
    st.error(f"Data retrieval failed: {e}")
    st.info(
        "Please use Refresh source data in the sidebar "
        "to retry the request."
    )
    st.stop()


if data.empty:
    st.error("No valid observations were retrieved.")
    st.stop()


if errors:
    with st.expander(
        "Data availability notice",
        expanded=False
    ):
        st.warning(
            "Some series could not be retrieved. "
            "Available series are analyzed below."
        )

        for error in errors:
            st.write(error)

        st.caption(
            "Use Refresh source data in the sidebar "
            "to retry unavailable series."
        )

        st.write(
            "Configured building materials series:",
            SERIES.get(
                "Building materials and garden equipment",
                "Not configured"
            )
        )


if TOTAL not in data["Series"].unique():
    st.error(
        "The primary retail sales series is unavailable."
    )
    st.stop()


# =========================================================
# SIDEBAR — ANALYTICAL FILTERS
# =========================================================

available = data[
    data["Value"].notna()
].copy()

if available.empty:
    st.error("No numeric observations are available.")
    st.stop()

min_year = int(available["Year"].min())
max_year = int(available["Year"].max())

default_start = min(
    max(min_year, 2022),
    max_year
)

if min_year == max_year:
    years = (min_year, max_year)
else:
    years = st.sidebar.slider(
        "Analysis period",
        min_value=min_year,
        max_value=max_year,
        value=(default_start, max_year)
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

st.sidebar.markdown("### Data provenance")

st.sidebar.markdown(
    "[U.S. Census Bureau]"
    "(https://www.census.gov/retail/)"
)

st.sidebar.markdown(
    "[Federal Reserve Economic Data]"
    "(https://fred.stlouisfed.org/)"
)

st.sidebar.caption(
    "Monthly economic series. "
    "Source data may be revised after publication."
)

st.sidebar.divider()

st.sidebar.markdown("### Source coverage")

st.sidebar.write(
    f"{available['Series'].nunique()} of "
    f"{len(SERIES)} configured series available"
)

st.sidebar.caption(
    "Independent Python analytics project. "
    "Not affiliated with the Census Bureau or FRED."
)


# =========================================================
# EXECUTIVE KPIs
# =========================================================

kpis = executive_kpis(filtered)

retail = kpis["retail"]
inventory = kpis["inventory"]
ratio = kpis["ratio"]

if retail is None:
    st.warning(
        "No retail sales observations in this period."
    )
    st.stop()

st.caption(
    f"Analysis window: {years[0]}–{years[1]}  |  "
    f"Latest selected retail observation: "
    f"{month_label(retail['Date'])}"
)

a, b, c, d = st.columns(4)

a.metric(
    "Monthly retail & food services sales",
    billions(retail["Value"])
)

b.metric(
    "Year-over-year sales growth",
    pct(retail["YoY"])
)

c.metric(
    "Month-over-month sales growth",
    pct(retail["MoM"])
)

d.metric(
    "Inventory-to-sales ratio",
    number(ratio["Value"])
    if ratio is not None else "N/A"
)

if ratio is not None:
    st.caption(
        f"Sales reference: {month_label(retail['Date'])}. "
        f"Inventory ratio reference: "
        f"{month_label(ratio['Date'])}. "
        "Release dates may differ."
    )

st.divider()


# =========================================================
# NAVIGATION
# =========================================================

overview, sectors, inventory_tab, statistics, findings, methodology = st.tabs([
    "Executive Overview",
    "Sector Intelligence",
    "Inventory & Demand",
    "Statistical Analysis",
    "Strategic Findings",
    "Data & Methodology"
])

snapshot, comparison_date = sector_snapshot(sector_data)

risk = growth_risk_matrix(sector_data)

inventory_gap = inventory_analysis(filtered)

retail_trend = filtered[
    filtered["Series"] == TOTAL
].sort_values("Date")


# =========================================================
# 01. EXECUTIVE OVERVIEW
# =========================================================

with overview:

    section("01", "The state of U.S. retail")

    st.markdown(
        "A macro-level assessment of retail demand, "
        "growth momentum and commercial performance."
    )

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=retail_trend["Date"],
        y=retail_trend["Value"] / 1000,
        name="Monthly sales",
        line=dict(color=BLUE, width=2.8)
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
        yaxis_title="USD billions",
        xaxis_title=""
    )

    show_chart(fig, 420)

    insight(
        f"Monthly retail and food services sales reached "
        f"<b>{billions(retail['Value'])}</b> in "
        f"{month_label(retail['Date'])}, with "
        f"year-over-year nominal growth of "
        f"<b>{pct(retail['YoY'])}</b>."
    )

    left, right = st.columns(2)

    with left:

        growth = retail_trend.dropna(
            subset=["YoY"]
        )

        if not growth.empty:

            fig = go.Figure(go.Bar(
                x=growth["Date"],
                y=growth["YoY"],
                marker_color=[
                    BLUE if x >= 0 else RED
                    for x in growth["YoY"]
                ]
            ))

            fig.update_layout(
                title="Year-over-year sales growth",
                yaxis_title="Growth (%)"
            )

            show_chart(fig)

        else:
            st.info("Annual growth data unavailable.")

    with right:

        growth = retail_trend.dropna(
            subset=["MoM"]
        )

        if not growth.empty:

            fig = go.Figure(go.Bar(
                x=growth["Date"],
                y=growth["MoM"],
                marker_color=[
                    MID_BLUE if x >= 0 else RED
                    for x in growth["MoM"]
                ]
            ))

            fig.update_layout(
                title="Month-over-month sales momentum",
                yaxis_title="Growth (%)"
            )

            show_chart(fig)

        else:
            st.info("Monthly growth data unavailable.")

    source_note(
        "Source: U.S. Census Bureau via FRED, RSAFS. "
        "Seasonally adjusted nominal sales. "
        "Growth is not adjusted for inflation."
    )

    if not snapshot.empty:

        st.subheader(
            "Growth across retail sectors"
        )

        chart_data = snapshot.sort_values("YoY")

        fig = go.Figure(go.Bar(
            x=chart_data["YoY"],
            y=chart_data["Series"],
            orientation="h",
            marker_color=[
                BLUE if x >= 0 else RED
                for x in chart_data["YoY"]
            ],
            text=[
                f"{x:+.1f}%"
                for x in chart_data["YoY"]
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

        show_chart(fig, 490)


# =========================================================
# 02. SECTOR INTELLIGENCE
# =========================================================

with sectors:

    section("02", "Where are the growth opportunities?")

    if snapshot.empty:

        st.info(
            "Select sectors with sufficient historical data."
        )

    else:

        leader = snapshot.iloc[0]
        laggard = snapshot.iloc[-1]

        a, b, c = st.columns(3)

        a.metric(
            "Leading sector growth",
            pct(leader["YoY"])
        )

        b.metric(
            "Lowest sector growth",
            pct(laggard["YoY"])
        )

        c.metric(
            "Growth dispersion",
            f"{leader['YoY'] - laggard['YoY']:.1f} pp"
        )

        insight(
            f"<b>{leader['Series']}</b> leads the selected "
            f"sector comparison at {pct(leader['YoY'])}, "
            f"while <b>{laggard['Series']}</b> records "
            f"{pct(laggard['YoY'])}. The comparison uses "
            f"the common observation month of "
            f"{month_label(comparison_date)}."
        )

        st.subheader("Relative sector performance")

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
                title="Indexed retail sector performance"
            )

            fig.add_hline(
                y=100,
                line_dash="dot",
                line_color=GREY
            )

            fig.update_layout(
                yaxis_title="Index, starting month = 100",
                legend_title=""
            )

            show_chart(fig, 520)

            source_note(
                "Indexing allows relative growth comparisons "
                "between sectors of different absolute sizes."
            )

        else:
            st.info(
                "No common starting month is available."
            )

        st.subheader("Growth versus volatility")

        if not risk.empty:

            plot_risk = risk[
                risk["Value"] > 0
            ].copy()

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

                source_note(
                    "Bubble size represents monthly nominal "
                    "sales. Volatility is the rolling standard "
                    "deviation of monthly growth. "
                    "It is not a forecast of risk."
                )

        else:
            st.info(
                "Insufficient data for volatility analysis."
            )

        st.subheader("Sector performance scorecard")

        scorecard = snapshot[[
            "Series",
            "Value",
            "YoY",
            "MoM",
            "Volatility12M"
        ]].copy()

        scorecard["Value"] = (
            scorecard["Value"] / 1000
        )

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


# =========================================================
# 03. INVENTORY AND DEMAND
# =========================================================

with inventory_tab:

    section("03", "Inventory pressures and demand")

    st.markdown(
        "Examining whether inventory accumulation "
        "is moving in line with commercial demand."
    )

    inventory_trend = filtered[
        filtered["Series"] == INVENTORY
    ].dropna(subset=["Value"])

    ratio_trend = filtered[
        filtered["Series"] == RATIO
    ].dropna(subset=["Value"])

    a, b = st.columns(2)

    a.metric(
        "Latest retail inventories",
        billions(inventory["Value"])
        if inventory is not None else "N/A"
    )

    b.metric(
        "Inventory year-over-year growth",
        pct(inventory["YoY"])
        if inventory is not None else "N/A"
    )

    if inventory is not None:
        st.caption(
            "Inventory reference month: "
            + month_label(inventory["Date"])
        )

    if not inventory_trend.empty:

        fig = px.line(
            inventory_trend,
            x="Date",
            y=inventory_trend["Value"] / 1000,
            title="Total retail inventory levels",
            color_discrete_sequence=[BLUE]
        )

        fig.update_traces(line_width=2.8)

        fig.update_layout(
            yaxis_title="USD billions",
            xaxis_title=""
        )

        show_chart(fig, 370)

    if not ratio_trend.empty:

        fig = px.line(
            ratio_trend,
            x="Date",
            y="Value",
            title="Retail inventory-to-sales ratio",
            color_discrete_sequence=[BLUE]
        )

        fig.update_traces(line_width=3)

        fig.add_hline(
            y=ratio_trend["Value"].median(),
            line_dash="dot",
            line_color=GREY,
            annotation_text="Period median"
        )

        fig.update_layout(
            yaxis_title="Inventory-to-sales ratio"
        )

        show_chart(fig, 400)

        insight(
            "A rising inventory-to-sales ratio may indicate "
            "that inventories are accumulating relative to "
            "sales. It can also reflect deliberate inventory "
            "investment or changes in product mix."
        )

    if not inventory_gap.empty:

        fig = go.Figure()

        fig.add_trace(go.Scatter(
            x=inventory_gap["Date"],
            y=inventory_gap[INVENTORY],
            name="Retail inventory growth",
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
            title="Inventory growth versus demand growth",
            yaxis_title="Year-over-year growth (%)"
        )

        show_chart(fig, 410)

        fig = go.Figure(go.Bar(
            x=inventory_gap["Date"],
            y=inventory_gap["GrowthGap"],
            marker_color=[
                RED if x > 0 else BLUE
                for x in inventory_gap["GrowthGap"]
            ]
        ))

        fig.update_layout(
            title="Inventory-demand growth gap",
            yaxis_title="Percentage points"
        )

        show_chart(fig, 360)

        latest_gap = inventory_gap.iloc[-1]

        gap_value = latest_gap["GrowthGap"]

        if gap_value > 0:
            direction = "outpaced"
        elif gap_value < 0:
            direction = "trailed"
        else:
            direction = "matched"

        insight(
            f"In {month_label(latest_gap['Date'])}, "
            f"retail inventory growth {direction} retail "
            f"and food services sales growth by "
            f"<b>{abs(gap_value):.1f} percentage points</b>. "
            "This is a directional commercial indicator, "
            "not a measurement of excess stock or financial loss."
        )

    else:

        st.info(
            "Sufficient matched inventory and sales "
            "observations are not available."
        )

    source_note(
        "Sources: RETAILIMSA, RETAILIRSA and RSAFS via FRED. "
        "Inventory and retail-plus-food-services sales have "
        "different coverage. The growth gap is indicative, "
        "not a like-for-like inventory efficiency measure."
    )


# =========================================================
# 04. STATISTICAL ANALYSIS
# =========================================================

with statistics:

    section("04", "Understanding statistical patterns")

    st.subheader("Correlation across retail sectors")

    if not sector_data.empty:
        corr = correlation_matrix(sector_data)
    else:
        corr = pd.DataFrame()

    if (
        not corr.empty
        and corr.notna().any().any()
    ):

        fig = px.imshow(
            corr,
            text_auto=".2f",
            aspect="auto",
            zmin=-1,
            zmax=1,
            color_continuous_scale=[
                RED,
                WHITE,
                BLUE
            ],
            title="Pearson correlation of monthly growth rates"
        )

        show_chart(fig, 560)

        insight(
            "Positive correlations indicate sectors that "
            "historically moved in similar directions. "
            "Negative correlations indicate opposing "
            "movements. Correlation does not establish causation."
        )

        source_note(
            "Pearson correlations use monthly growth rates, "
            "with a minimum of 12 paired observations. "
            "Missing values are excluded pairwise."
        )

    else:

        st.info(
            "Insufficient selected sector data "
            "for correlation analysis."
        )

    st.subheader("Monthly growth patterns")

    pattern_series = st.selectbox(
        "Select series for growth analysis",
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
            color_continuous_scale=[
                RED, WHITE, BLUE
            ],
            color_continuous_midpoint=0,
            labels={"color": "Growth (%)"},
            title="Monthly sales growth by calendar period"
        )

        show_chart(fig, 370)

        source_note(
            "The underlying sales series are seasonally "
            "adjusted. This chart shows remaining monthly "
            "growth variation, not raw seasonal demand."
        )

    else:
        st.info("Monthly growth observations unavailable.")

    st.subheader("Unusual growth observations")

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
            mode="lines",
            name="Monthly growth",
            line=dict(color=BLUE, width=2)
        ))

        fig.add_trace(go.Scatter(
            x=anomalies["Date"],
            y=anomalies["MoM"],
            mode="markers",
            name="Flagged observation",
            marker=dict(
                color=RED,
                size=10
            )
        ))

        fig.update_layout(
            title="Rolling Z-score anomaly detection",
            yaxis_title="Monthly growth (%)"
        )

        show_chart(fig, 400)

        eligible_count = int(
            anomaly_data["ZScore"].notna().sum()
        )

        insight(
            f"<b>{len(anomalies)}</b> of "
            f"{eligible_count} eligible observations were "
            "flagged as unusual relative to the preceding "
            "12 months. These are statistical investigation "
            "signals, not evidence of data errors or failures."
        )

        source_note(
            "An anomaly is flagged when the absolute Z-score "
            "is at least 2, using the previous 12 monthly "
            "growth observations as the reference window."
        )

    else:
        st.info("Insufficient data for anomaly detection.")

    st.subheader("Growth distribution across sectors")

    distribution = sector_data.dropna(
        subset=["MoM"]
    )

    if not distribution.empty:

        fig = px.box(
            distribution,
            x="MoM",
            y="Series",
            orientation="h",
            color_discrete_sequence=[BLUE],
            points="outliers",
            title="Distribution of monthly sector growth"
        )

        fig.update_layout(
            xaxis_title="Monthly growth (%)",
            yaxis_title=""
        )

        show_chart(fig, 510)


# =========================================================
# 05. STRATEGIC FINDINGS
# =========================================================

with findings:

    section("05", "From data to commercial decisions")

    st.markdown(
        "An executive interpretation of the selected "
        "market conditions and analytical results."
    )

    st.subheader("01 — Monitor demand momentum")

    insight(
        f"Retail and food services sales reached "
        f"<b>{billions(retail['Value'])}</b> in "
        f"{month_label(retail['Date'])}. "
        f"Annual nominal growth was "
        f"{pct(retail['YoY'])}, while monthly growth "
        f"was {pct(retail['MoM'])}.",
        label="EVIDENCE"
    )

    st.markdown(
        "**Management implication:** Use both annual "
        "and monthly growth to distinguish longer-term "
        "performance from short-term changes in demand."
    )

    st.divider()

    st.subheader("02 — Prioritize sector opportunities")

    if not snapshot.empty:

        leader = snapshot.iloc[0]
        laggard = snapshot.iloc[-1]

        insight(
            f"{leader['Series']} leads the selected "
            f"sector comparison at "
            f"<b>{pct(leader['YoY'])}</b>, while "
            f"{laggard['Series']} records "
            f"{pct(laggard['YoY'])}.",
            label="EVIDENCE"
        )

        st.markdown(
            "**Management implication:** Investigate "
            "the drivers of sector growth before "
            "allocating commercial resources. "
            "Complement nominal growth with profitability, "
            "market share and inflation-adjusted demand."
        )

    else:

        st.info("Insufficient comparable sector data.")

    st.divider()

    st.subheader("03 — Evaluate inventory exposure")

    if not inventory_gap.empty:

        gap = inventory_gap.iloc[-1]

        insight(
            f"The latest matched inventory-demand growth "
            f"gap is <b>{gap['GrowthGap']:+.1f} "
            f"percentage points</b> for "
            f"{month_label(gap['Date'])}.",
            label="EVIDENCE"
        )

        st.markdown(
            "**Management implication:** Evaluate inventory "
            "turnover, product-level demand forecasts and "
            "working capital requirements before changing "
            "purchasing or replenishment policies."
        )

    else:

        st.info("Insufficient matched inventory data.")

    st.divider()

    st.subheader("04 — Build an early-warning framework")

    if not risk.empty:

        volatile = risk.sort_values(
            "Volatility12M",
            ascending=False
        ).iloc[0]

        insight(
            f"{volatile['Series']} exhibits the highest "
            f"recent monthly growth volatility among "
            f"the selected comparable sectors, at "
            f"<b>{volatile['Volatility12M']:.2f}%</b>.",
            label="EVIDENCE"
        )

    st.markdown(
        "**Management implication:** Combine volatility "
        "monitoring and anomaly detection with external "
        "economic indicators to investigate emerging "
        "commercial risks."
    )

    st.divider()

    st.subheader("Proposed executive monitoring framework")

    monitoring = pd.DataFrame({
        "Indicator": [
            "Retail sales growth",
            "Sector growth dispersion",
            "Inventory-to-sales ratio",
            "Inventory-demand growth gap",
            "Growth volatility",
            "Statistical anomalies"
        ],
        "Frequency": [
            "Monthly",
            "Monthly",
            "Monthly",
            "Monthly",
            "Monthly",
            "Monthly"
        ],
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

    source_note(
        "Recommendations are proposed management actions "
        "derived from descriptive analysis. They are not "
        "verified intervention outcomes."
    )


# =========================================================
# 06. DATA AND METHODOLOGY
# =========================================================

with methodology:

    section("06", "Research methodology and reproducibility")

    st.markdown("""
    ### Research objective

    Assess the performance of the U.S. retail industry
    through demand trends, sector benchmarking,
    inventory indicators and statistical analysis.

    ### Data source

    Official U.S. Census Bureau economic series distributed
    through Federal Reserve Economic Data (FRED).

    The application retrieves available monthly observations
    beginning in 2019. The dashboard defaults to a more
    recent analytical window.

    ### Analytical pipeline

    1. Retrieve monthly economic series using Python.
    2. Validate response formats and numeric observations.
    3. Standardize dates and remove duplicate series-date records.
    4. Reindex observations to calendar months.
    5. Engineer growth, moving-average and volatility features.
    6. Benchmark retail sectors using a common reference month.
    7. Conduct correlation and anomaly analysis.
    8. Translate descriptive findings into management implications.
    """)

    audit = data_quality(raw, data)

    cols = st.columns(3)

    for i, (label, value) in enumerate(audit.items()):
        cols[i % 3].metric(
            label,
            f"{value:,}"
        )

    st.subheader("Source coverage and freshness")

    coverage = source_coverage(data)

    st.dataframe(
        coverage,
        hide_index=True,
        use_container_width=True
    )

    st.subheader("Source configuration and availability")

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

    dictionary = pd.DataFrame([
        {
            "Metric": "MoM growth",
            "Definition": (
                "(Current / previous month - 1) × 100"
            )
        },
        {
            "Metric": "YoY growth",
            "Definition": (
                "(Current / same month last year - 1) × 100"
            )
        },
        {
            "Metric": "Rolling average",
            "Definition": (
                "Mean of the latest three monthly values"
            )
        },
        {
            "Metric": "Indexed performance",
            "Definition": (
                "Value relative to common starting month = 100"
            )
        },
        {
            "Metric": "Growth volatility",
            "Definition": (
                "12-month standard deviation of MoM growth"
            )
        },
        {
            "Metric": "Growth gap",
            "Definition": (
                "Inventory YoY growth minus sales YoY growth"
            )
        },
        {
            "Metric": "Z-score",
            "Definition": (
                "Deviation from previous 12-month mean "
                "in standard deviations"
            )
        },
        {
            "Metric": "Pearson correlation",
            "Definition": (
                "Linear association between monthly growth rates"
            )
        }
    ])

    st.dataframe(
        dictionary,
        hide_index=True,
        use_container_width=True
    )

    st.markdown("""
    ### Research limitations

    - Sales values are nominal and not adjusted for inflation.
    - Aggregated industry data does not contain individual
      customer transactions.
    - Profitability, cancellations and customer churn
      cannot be measured directly.
    - Economic series may be revised after publication.
    - Release dates and latest observation months may differ.
    - Inventory and sales series have different industry coverage.
    - The growth-risk matrix uses descriptive volatility,
      not a predictive risk model.
    - Correlations and statistical anomalies do not
      establish causation.
    - The selected sectors do not necessarily represent
      the entire retail industry.
    - Growth categories are heuristic, not validated
      investment or business classifications.
    - Unavailable source series are excluded from calculations.
    - Growth calculations may use observations preceding
      the selected display period.
    """)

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


# =========================================================
# FOOTER
# =========================================================

st.divider()

st.markdown(
    """
    <div class="eyebrow">
        BEYOND THE SALE / INDEPENDENT ANALYTICS RESEARCH
    </div>
    """,
    unsafe_allow_html=True
)

st.caption(
    "Built with Python, Pandas, NumPy, Plotly and Streamlit. "
    "Data: U.S. Census Bureau via FRED. "
    "Independent educational and portfolio project."
)
