# Stock Market Risk and Performance Analysis
### RELIANCE vs ASIANPAINT | Historical Data Analytics & Financial Risk Assessment

A Python-based data analytics project that compares the historical stock market performance of **RELIANCE** and **ASIANPAINT** using statistical analysis, financial metrics, risk assessment, and data visualization.

The project focuses on identifying historical market trends, evaluating stock volatility, understanding trading behaviour, comparing financial performance, and translating analytical findings into actionable business insights.

---

## Project Overview

This project performs an end-to-end analysis of historical stock market data covering two major Indian companies: RELIANCE and ASIANPAINT.

Using historical trading records from January 2000 to April 2021, the analysis explores price movements, daily returns, trading volumes, volatility, moving averages, maximum drawdowns, and relationships between the two stocks.

The objective is not just to visualize historical stock data, but to understand what the data reveals and how those findings can support better financial analysis and risk management decisions.

## Objectives

- Perform data cleaning and preprocessing on historical stock market data.
- Understand long-term stock price movements and trading patterns.
- Compare RELIANCE and ASIANPAINT based on financial performance.
- Analyse daily returns and annual price returns.
- Evaluate stock volatility and historical downside risk.
- Identify relationships between stock returns and trading volume.
- Visualize important financial metrics and market trends.
- Convert analytical findings into practical business recommendations.

## Dataset Overview

| Attribute | Details |
|---|---|
| Dataset | RELIANCE and ASIANPAINT Historical Stock Data |
| Total Records | 10,612 |
| Companies | 2 |
| RELIANCE Records | 5,306 |
| ASIANPAINT Records | 5,306 |
| Start Date | 03 January 2000 |
| End Date | 30 April 2021 |
| Total Columns | 15 |
| Data Type | Historical Stock Market Data |

The dataset contains historical stock information, including opening price, closing price, highest price, lowest price, trading volume, and other available market attributes.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Pandas | Data manipulation and analysis |
| NumPy | Numerical computations |
| Matplotlib | Data visualization |
| Seaborn | Statistical visualization |

## Analysis Performed

### 1. Data Cleaning and Preprocessing
- Dataset loading and initial inspection.
- Missing value and duplicate checks.
- Data type and consistency validation.
- Identification of unusual price movements.
- Data quality assessment.
- Preservation of the original dataset.

### 2. Exploratory Data Analysis
- Historical stock price comparison.
- Trading volume analysis.
- Descriptive statistical analysis.
- Daily and annual return analysis.
- Company-wise performance comparison.

### 3. Financial Analysis
- Daily percentage returns.
- Annual price returns.
- Moving average analysis.
- Rolling volatility.
- Annualized volatility.
- Maximum drawdown analysis.

### 4. Statistical Analysis
- Mean, median and standard deviation.
- Return distribution analysis.
- Correlation analysis.
- Trading volume relationships.
- Comparative statistical evaluation.

### 5. Business Insights and Decision Support

The analytical results are translated into practical recommendations related to:

- Historical risk comparison.
- Portfolio diversification assessment.
- Trading activity analysis.
- Volatility monitoring.
- Drawdown monitoring.
- Financial data quality improvement.

---

## Key Findings

The following are some of the major findings from the historical analysis.

| Metric | ASIANPAINT | RELIANCE |
|---|---:|---:|
| Historical Records | 5,306 | 5,306 |
| Average Closing Price | 1,247.41 | 1,011.32 |
| Average Daily Volume | 509,672 | 5,583,028 |
| Break-Excluded Annualized Volatility | 28.15% | 34.77% |
| Deepest Segmented Drawdown | -44.94% | -68.35% |
| Average Annual Price Return* | 30.62% | 19.27% |
| Positive Full Years | 16/21 | 13/21 |
| Days Above 200-Day Moving Average | 71.30% | 59.52% |

*Average annual price returns exclude identified break years and are a sensitivity analysis, not verified total investment returns.*

### Important Insights

1. **Trading Activity:** RELIANCE recorded approximately 11 times the average daily trading volume of ASIANPAINT.

2. **Volatility:** RELIANCE showed higher break-excluded annualized volatility than ASIANPAINT.

3. **Downside Risk:** RELIANCE experienced a deeper segmented maximum drawdown.

4. **Annual Price Returns:** ASIANPAINT showed stronger average annual price returns when identified break years were excluded.

5. **Stock Correlation:** The daily return correlation between the two companies was approximately 0.1697, indicating a weak positive relationship.

6. **Volume and Price Direction:** Trading volume showed only a weak relationship with daily returns.

7. **Market Behaviour:** Rolling volatility analysis revealed that risk levels changed considerably across historical periods.

## Visualizations

The project includes eight visualizations to communicate the analytical results.

| Visualization | Purpose |
|---|---|
| Historical Price Comparison | Compare long-term stock price movements |
| Trading Volume Comparison | Understand trading activity |
| Annual Returns Comparison | Evaluate yearly price performance |
| Daily Returns Distribution | Study daily return behaviour |
| Correlation Heatmap | Identify relationships between variables |
| Moving Average Analysis | Understand historical price trends |
| Rolling Volatility Comparison | Monitor changing market risk |
| Maximum Drawdown | Evaluate historical downside movements |

All visualizations are available in the `visualizations/` directory.

## Business Recommendations

Based on the historical findings, the analysis suggests:

- Monitor rolling volatility to identify changes in market risk.
- Use drawdown measurements as part of historical risk assessment.
- Evaluate low-correlation assets when studying portfolio diversification.
- Consider trading volume as an indicator of market activity, not as a standalone price-direction signal.
- Use corporate-action-adjusted prices for more reliable long-term performance comparisons.
- Improve data quality before using historical metrics for investment decisions.

These recommendations support analytical decision-making and should not be interpreted as direct buy, sell, or hold instructions.

## Project Structure

```text
stock-market-risk-and-performance-analysis/
│
├── RELIANCE_plus_ASIANPAINT_historical_data.csv
├── cleaned_stock_market_data.csv
├── run_analysis.py
├── requirements.txt
├── FINAL_STOCK_MARKET_ANALYSIS_REPORT.md
├── FINAL_STOCK_MARKET_ANALYSIS_REPORT.pdf
├── README.md
│
└── visualizations/
    ├── historical_price_comparison.png
    ├── trading_volume_comparison.png
    ├── annual_returns_comparison.png
    ├── daily_returns_distribution.png
    ├── correlation_heatmap.png
    ├── moving_average_analysis.png
    ├── rolling_volatility_comparison.png
    └── maximum_drawdown.png
```

## Installation and Execution

### Prerequisites

- Python 3.10 or later recommended.
- pip package manager.

### 1. Clone the Repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
```

### 2. Navigate to the Project Directory

```bash
cd stock-market-risk-and-performance-analysis
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the Analysis

```bash
python run_analysis.py
```

The script executes the analysis pipeline and regenerates the cleaned dataset, visualizations, and final analytical report.

## Important Limitations

- Historical stock prices are not verified as corporate-action adjusted.
- Dividend information and total-return data are unavailable.
- Four significant price breaks were identified using a daily return threshold of below -35%. Their exact corporate-action treatment is not verified.
- Break-excluded volatility and segmented drawdowns are sensitivity analyses, not substitutes for adjusted historical prices.
- The 2021 dataset covers only January to April.
- The analysis includes only two companies and does not represent the entire Indian stock market.
- Correlation indicates association, not causation.
- Historical performance does not guarantee future results.

## Future Scope

Potential improvements include:

- Incorporating verified corporate-action-adjusted stock prices.
- Expanding the analysis to additional NIFTY 50 companies.
- Performing sector-level performance comparisons.
- Conducting deeper portfolio diversification and risk analysis.
- Integrating more recent historical stock market data.
- Developing an interactive financial analytics dashboard.

## Conclusion

This project demonstrates how historical stock market data can be transformed into meaningful financial insights through data cleaning, exploratory analysis, statistical evaluation, financial metrics, and visualization.

The comparison between RELIANCE and ASIANPAINT highlights differences in trading activity, historical volatility, downside risk, and annual price performance.

More importantly, the project demonstrates the role of data analytics in identifying market patterns, evaluating risk, and supporting evidence-based financial decision-making.

---

**Project Category:** Data Analytics | Financial Analysis | Stock Market Research

**Disclaimer:** This project is intended for educational and analytical purposes only. It does not provide financial or investment advice.
