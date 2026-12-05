# Beyond the Sale
### U.S. Retail Market & Commercial Intelligence

An interactive retail intelligence dashboard that transforms
official U.S. economic data into actionable insights for
commercial strategy, demand monitoring, sector benchmarking,
and inventory planning.

## Live Dashboard

[Explore Beyond the Sale](https://revenue-blind-spot.streamlit.app/)

An interactive commercial intelligence platform powered by
official U.S. retail and economic data.

## Business Problem

Retail decision-makers operate in an environment characterized
by changing consumer spending patterns, uneven sector growth,
and inventory uncertainty.

This project explores four strategic questions:

- How is overall U.S. retail demand evolving?
- Which retail sectors demonstrate stronger growth momentum?
- Is inventory growth keeping pace with sales growth?
- Which statistical indicators can support early risk detection?

## Data Sources

- U.S. Census Bureau
- Federal Reserve Economic Data (FRED)
- 14 official monthly economic time series
- 11 retail and food service categories
- Historical observations beginning in January 2019
- Automated retrieval of newly available source observations

The application retrieves data directly from FRED and
caches results for one hour.

## Key Findings

Snapshot based on October 2026 retail sales observations:

- Monthly retail and food services sales reached $748.2 billion.
- Nominal sales increased 6.8% year-over-year and 0.2%
  month-over-month.
- Nonstore retailers led sector growth at 11.8%.
- The growth dispersion between the highest and lowest
  performing sectors was approximately 10.9 percentage points.
- The inventory-demand growth gap was -1.9 percentage points
  in September 2026.
- Furniture and home furnishings recorded the highest recent
  monthly growth volatility among comparable sectors at 1.69%.

These findings represent a dated analytical snapshot.
Dashboard results change as source data is updated.

## Dashboard Features

### Executive Overview
- Retail sales trends
- Executive KPI scorecard
- Year-over-year and month-over-month growth
- Three-month moving averages
- Sector growth comparisons

### Sector Intelligence
- Indexed sector performance
- Growth-risk matrix
- Growth volatility analysis
- Downloadable sector scorecard

### Inventory & Demand
- Retail inventory trends
- Inventory-to-sales ratio
- Inventory-demand growth gap

### Statistical Analysis
- Pearson correlation analysis
- Monthly growth heatmaps
- Rolling Z-score anomaly detection
- Growth distribution and outlier visualization

### Strategic Findings
- Dynamic evidence-based insights
- Proposed management actions
- Executive monitoring framework

### Data & Methodology
- Data quality audit
- Source availability and freshness
- Data dictionary
- Downloadable analytical dataset
- Research limitations

## Analytical Methodology

1. Automated data ingestion through FRED.
2. Data validation, cleaning, and monthly date standardization.
3. Missing observation and duplicate handling.
4. Feature engineering using growth rates and rolling statistics.
5. Comparable-period sector benchmarking.
6. Correlation, volatility, and anomaly analysis.
7. Translation of findings into commercial implications.

## Technology Stack

- Python
- Pandas
- NumPy
- Plotly
- Streamlit
- Requests
- GitHub
- Streamlit Community Cloud

## Repository Structure

    retail-revenue-intelligence/
    ├── app.py
    ├── analysis.py
    ├── requirements.txt
    ├── .streamlit/
    │   └── config.toml
    ├── README.md
    └── LICENSE

## Run Locally

    pip install -r requirements.txt
    streamlit run app.py

## Research Limitations

- Sales figures are nominal and not inflation-adjusted.
- Aggregated economic data does not capture customer-level behavior.
- Profitability and actual revenue losses cannot be measured.
- Inventory and sales series have different industry coverage.
- Correlation does not establish causation.
- Volatility and anomaly indicators are descriptive, not predictive.
- Source observations may be revised.

## Official Sources

- U.S. Census Bureau: https://www.census.gov/retail/
- FRED: https://fred.stlouisfed.org/

## License

MIT License applies to the project code.
Source data remains subject to its original usage terms.

Independent analytics research and portfolio project.
