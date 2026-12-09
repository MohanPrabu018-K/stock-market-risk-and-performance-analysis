# Final Stock Market Analysis Report

**Companies:** RELIANCE and ASIANPAINT  
**Dataset:** `RELIANCE_plus_ASIANPAINT_historical_data.csv`  
**Analysis period:** 2000-01-03 to 2021-04-30  
**Prepared by:** Automated, reproducible Python analysis  
**Tools:** Pandas, NumPy, Matplotlib, Seaborn

## 1. Executive Summary

The dataset contains **10,612 validated daily records** for two companies, with **5,305 daily return observations per company**. Both companies have equal record coverage, but 2021 is a partial year ending in April. ASIANPAINT had the higher nominal average closing price (23.35% higher than RELIANCE) while RELIANCE had roughly **11x** ASIANPAINT's average daily trading volume.

The most important analytical result is that **the raw prices are not corporate-action adjusted**. Four one-day declines below -35% dominate raw return, volatility, and drawdown statistics. After treating those dates as structural breaks, RELIANCE was more volatile (annualized volatility **34.77%** vs **28.15%**) and experienced the deeper genuine drawdown (**-79.01%** raw; **-68.35%** within segments), while ASIANPAINT showed stronger typical annual price returns on a break-excluded basis (**30.62%** vs **19.27%**). These are descriptive price-only results, not investment returns.

The project therefore supports comparative analysis of price behaviour, liquidity, volatility, and drawdowns, but **does not support a reliable long-term total-return ranking** until verified corporate-action adjustment factors are added.

## 2. Project Objective

The objective is to convert raw daily stock data into a clear, evidence-based analysis of two companies. The project covers data quality, exploratory statistics, return and risk measurement, comparative performance, visualization, and decision support. It deliberately avoids machine learning, price prediction, and buy/sell recommendations.

## 3. Dataset Description

| Property | Value |
|---|---|
| Rows | 10,612 |
| Columns | 15 |
| Companies | ASIANPAINT, RELIANCE |
| Records per company | 5,306 each |
| Series | EQ |
| Start date | 2000-01-03 |
| End date | 2021-04-30 |
| Full calendar years | 2000-2020 |
| Partial year | 2021 (80 records per company, Jan-Apr) |
| Duplicates | 0 |

The 15 columns are Date, Symbol, Series, Prev Close, Open, High, Low, Last, Close, VWAP, Volume, Turnover, Trades, Deliverable Volume, and %Deliverble. OHLCV fields are complete. Trades and deliverable fields contain genuine historical availability gaps.

## 4. Data Quality Findings

The audit found no duplicate rows, no invalid dates, no zero/negative prices, and no core OHLC violations. It did find **5,700 missing Trades**, **1,023 missing Deliverable Volume**, and **1,023 missing %Deliverble** values, plus **6** deliverable-volume contradictions, **17** percentage inconsistencies, one anomalous Last price, a turnover scaling factor of approximately **100,000x**, and four extreme one-day declines.

| Issue | Evidence | Affected calculations | Safe use? | Handling |
|---|---|---|---|---|
| Missing `Trades` | 5,700 values; first usable date 2011-06-01 | Trade-count statistics, Volume-vs-Trades correlation, activity analysis before mid-2011 | Only for 2011-06 onward; not full period | Retained as missing; no zero-fill; metrics labelled by availability |
| Missing `Deliverable Volume` / `%Deliverble` | 1,023 values; 2000-2001 fully missing, with isolated gaps later; first usable date 2002-01-01 | Delivery ratios, delivery-volume correlations, delivery-based liquidity views | Available from 2002-01-01 with gaps; not full period | Retained as missing; no imputation |
| Deliverable volume above traded volume | 6 records | Reliability of delivery totals and delivery percentages | Volume and Close remain usable; delivery totals are questionable | Retained and flagged; not used for primary conclusions |
| `%Deliverble` inconsistency | 17 records differ from Deliverable/Volume by over 1 pp | Reported delivery percentage, delivery-ratio analysis | Use only with caution; recompute ratio if needed | Retained; no silent correction |
| Turnover scaling | Turnover is about 100,000x Volume x VWAP | Any turnover-based traded-value or liquidity comparison | Turnover is not safe for absolute comparisons | Excluded from primary analysis; Volume used instead |
| Anomalous `Last` price | 1 record: 2000-10-13 RELIANCE | Last-price-based returns | Close and OHLC are usable; Last is not used | Retained unchanged; documented |
| Extreme one-day declines | 4 records below -35% | Returns, volatility, cumulative returns, annual returns, drawdowns | Raw values are distorted; use only with explicit caveats | Retained; raw and break-conscious sensitivity results reported |
| Partial 2021 | 80 records per company, ending 2021-04-30 | 2021 annual return, annual volume, year-on-year comparisons | Not comparable with full calendar years | Labelled partial; excluded from full-year averages |

**Corporate-action limitation.** The four declines below -35% are ASIANPAINT on 2000-08-02 (-41.36%) and 2013-07-30 (-90.02%), and RELIANCE on 2009-11-26 (-51.53%) and 2017-09-07 (-50.28%). They are consistent with splits, bonus issues, or other structural events, but the file contains no adjustment factors. They are not described as genuine market losses, and no adjusted prices were invented.

## 5. Data Cleaning Summary

| Operation | Result |
|---|---:|
| Original rows | 10,612 |
| Final rows | 10,612 |
| Duplicate rows removed | 0 |
| Rows dropped for missing values | 0 |
| Missing values imputed | 0 |
| Invalid dates | 0 |
| Values coerced to missing | 0 |
| Zero/negative price values | 0 |
| Core OHLC violations | 0 |
| Record-level integrity check | PASS - all original values preserved |
| Original CSV unchanged | Yes (SHA-256 checked) |

Text fields were stripped and uppercased, Date was converted to datetime, market fields were converted with `pd.to_numeric(errors='coerce')`, prices were checked for logical consistency, and records were sorted by Date and Symbol. Volume, Trades, and Deliverable Volume use nullable `Int64` so whole-number values remain integers while genuine gaps remain visible. The original file was never modified.

## 6. Exploratory Data Analysis

### 6.1 Price and trading activity

| Metric | ASIANPAINT | RELIANCE |
|---|---:|---:|
| Average close (INR) | 1,247.41 | 1,011.32 |
| Median close (INR) | 889.47 | 938.27 |
| Close standard deviation (INR) | 1,074.48 | 571.05 |
| Close variance (INR squared) | 1,154,499.62 | 326,094.39 |
| Close minimum (INR) | 210.75 | 203.20 |
| Close maximum (INR) | 5,213.10 | 3,220.85 |
| Close Q1 (INR) | 416.26 | 572.51 |
| Close Q3 (INR) | 1,600.76 | 1,248.28 |
| Close IQR (INR) | 1,184.50 | 675.76 |
| Close skewness | 1.518 | 1.003 |
| Close excess kurtosis | 1.770 | 0.838 |
| Average daily volume | 509,672 | 5,583,028 |
| Median daily volume | 57,136 | 4,213,432 |
| Volume coefficient of variation | 1.675 | 0.893 |
| Average Trades (available period) | 41,346 | 145,231 |
| Average Deliverable Volume (available period) | 275,128 | 2,280,885 |

Both price distributions are right-skewed because the series trend upward and because structural breaks interrupt the level. Volume is much more dispersed than price: ASIANPAINT's volume coefficient of variation is **1.67**, versus **0.89** for RELIANCE. Mean volume is above median volume for both, confirming a long right tail of high-activity days.

### 6.2 Year-wise average closing price (selected years)

| Year | ASIANPAINT (INR) | RELIANCE (INR) |
|---|---:|---:|
| 2000 | 344.88 | 325.50 |
| 2005 | 433.00 | 656.65 |
| 2010 | 2,352.68 | 1,037.19 |
| 2015 | 820.47 | 915.56 |
| 2020 | 1,895.39 | 1,743.40 |
| 2021 | 2,523.53 | 2,008.50 |

ASIANPAINT's nominal average price rose strongly into 2012-2013, then fell after the 2013 structural break; RELIANCE peaked in 2008 and recovered more gradually. 2021 is partial and should not be compared directly with full years.

### 6.3 Trading volume by period

| Period | ASIANPAINT average volume | RELIANCE average volume | RELIANCE / ASIANPAINT |
|---|---:|---:|---:|
| 2000-2004 | 20,686 | 5,247,470 | 253.7x |
| 2005-2009 | 34,997 | 4,586,273 | 131.0x |
| 2010-2014 | 365,961 | 3,832,375 | 10.5x |
| 2015-2019 | 1,135,077 | 5,847,522 | 5.2x |
| 2020-2021 | 2,346,435 | 16,149,896 | 6.9x |

ASIANPAINT's average volume increased from **20,686** in 2000-2004 to **2,346,435** in 2020-2021, partly because a 10-for-1-style price reset increases the number of shares traded. RELIANCE's volume also rose, especially after 2017, but its growth was much smaller. The volume gap narrowed from roughly 254x in 2000-2004 to about 6.9x in 2020-2021.

### 6.4 Monthly return summary

| Metric | ASIANPAINT | RELIANCE |
|---|---:|---:|
| Months observed | 256 | 256 |
| Positive months | 158 | 134 |
| Negative months | 98 | 122 |
| Average monthly return | 1.44% | 1.16% |
| Median monthly return | 1.72% | 0.44% |
| Monthly standard deviation | 9.65% | 9.99% |
| Best month | 2020-12: 23.97% | 2020-04: 35.68% |
| Worst month | 2013-07: -89.23% | 2017-09: -51.50% |

The worst months are dominated by the flagged corporate-action dates and must not be interpreted as ordinary monthly losses. Calendar-month averages show no stable, high-confidence seasonal pattern; with only 22 observations per calendar month, apparent seasonality is weak evidence.

## 7. Statistical Analysis

### 7.1 Daily return distribution

| Metric | AP raw | AP ex-break | RELIANCE raw | RELIANCE ex-break |
|---|---:|---:|---:|---:|
| Observations | 5,305 | 5,303 | 5,305 | 5,303 |
| Mean | 0.0804% | 0.1053% | 0.0707% | 0.0900% |
| Median | 0.0305% | 0.0305% | 0.0562% | 0.0562% |
| Standard deviation | 2.2355% | 1.7731% | 2.4034% | 2.1904% |
| Variance (% squared) | 4.9975 | 3.1437 | 5.7763 | 4.7977 |
| Q1 | -0.766% | -0.765% | -1.061% | -1.060% |
| Q3 | 0.954% | 0.954% | 1.189% | 1.189% |
| IQR | 1.719% | 1.718% | 2.249% | 2.250% |
| 1st percentile | -4.40% | -4.38% | -6.17% | -6.13% |
| 99th percentile | 5.19% | 5.19% | 6.25% | 6.25% |
| Minimum | -90.02% | -32.56% | -51.53% | -25.29% |
| Maximum | 10.75% | 10.75% | 21.37% | 21.37% |
| Skewness | -14.021 | -0.987 | -3.636 | -0.072 |
| Excess kurtosis | 528.717 | 25.720 | 82.385 | 9.934 |
| Annualized volatility | 35.49% | 28.15% | 38.15% | 34.77% |

Raw returns are extremely non-normal: ASIANPAINT has skewness **-14.02** and excess kurtosis **528.7**, while RELIANCE has **-3.64** and **82.4**. After masking the four structural-break days, the distributions become much closer to ordinary equity return distributions, though still fat-tailed. The ex-break columns are a sensitivity check, not cleaned market data.

### 7.2 Outlier analysis

Using a simple 3-standard-deviation rule, ASIANPAINT has **32** outliers (0.60% of days) and RELIANCE has **68** (1.28%). Outliers were not deleted. The largest observations are the four structural declines plus genuine stress days such as the 2020 COVID sell-off. Outlier counts alone are not evidence of data errors.

### 7.3 Correlation analysis

| Relationship | ASIANPAINT | RELIANCE | Interpretation |
|---|---:|---:|---|
| Open vs Close | 0.9997 | 0.9989 | Extremely strong same-day price relationship |
| High vs Low | 0.9997 | 0.9991 | Daily range fields move together |
| Volume vs Trades | 0.8928 | 0.9541 | Strong activity relationship, available period only |
| Volume vs Deliverable Volume | 0.9064 | 0.8185 | Strong delivery-activity relationship, available period only |
| Volume vs Daily Return (Pearson) | 0.0331 | 0.0591 | Weak linear relationship |
| Volume vs Daily Return (Spearman) | 0.0622 | 0.0617 | Weak rank relationship |
| Volume vs Absolute Return | 0.1287 | 0.2956 | Busier days tend to have somewhat larger moves |
| Close vs Volume | 0.0638 | 0.1499 | Weak to modest; affected by long-term trends |

The two companies' daily returns have a **0.170** correlation. This is a weak positive relationship: the stocks often move independently, which is relevant for diversification analysis. Correlation is not causation, and the estimate is based on unadjusted prices.

## 8. Financial Performance Analysis

### 8.1 Annual returns

| Year | ASIANPAINT | RELIANCE |
|---|---:|---:|
| 2000 | -27.51% | 34.66% |
| 2001 | 0.64% | -10.40% |
| 2002 | 22.46% | -2.31% |
| 2003 | 2.97% | 92.36% |
| 2004 | -4.79% | -6.48% |
| 2005 | 81.37% | 63.52% |
| 2006 | 24.84% | 41.47% |
| 2007 | 48.47% | 125.05% |
| 2008 | -21.09% | -56.72% |
| 2009 | 102.39% | -13.08% |
| 2010 | 60.94% | -1.56% |
| 2011 | -9.82% | -34.35% |
| 2012 | 71.12% | 18.82% |
| 2013 | -88.92% | 6.48% |
| 2014 | 50.54% | 0.26% |
| 2015 | 17.94% | 14.27% |
| 2016 | 1.40% | 6.60% |
| 2017 | 28.06% | -15.12% |
| 2018 | 20.06% | 23.25% |
| 2019 | 30.14% | 35.06% |
| 2020 | 54.17% | 31.51% |
| 2021* | -8.62% | 0.35% |

*2021 is partial (January-April). ASIANPAINT's 2013 figure contains its flagged -90.02% price reset, and RELIANCE's 2009 and 2017 figures also contain flagged breaks. RELIANCE's worst year, 2008, is the genuine financial-crisis decline, not a structural break. Annual returns are price-only and exclude dividends.

Over full years 2000-2020, ASIANPAINT had **16 positive years out of 21** and RELIANCE had **13 out of 21**. ASIANPAINT's best year was 2009 (102.39%); its worst was 2013 (-88.92%, corporate-action affected). RELIANCE's best year was 2007 (125.05%); its worst was 2008 (-56.72%).

### 8.2 Comparable annual performance

| Metric | ASIANPAINT | RELIANCE |
|---|---:|---:|
| Comparison window | 2001-2020 | 2001-2020 |
| Break years removed from window | 2013 | 2009, 2017 |
| Comparable full years | 19 | 18 |
| Average annual return | 30.62% | 19.27% |
| Median annual return | 24.84% | 10.44% |
| Annual return standard deviation | 33.35% | 42.84% |
| Best comparable year | 102.39% | 125.05% |
| Worst comparable year | -21.09% | -56.72% |

On this break-excluded, price-only basis ASIANPAINT has the higher average annual return and lower annual-return volatility. This is **not** a total-return ranking: the excluded years are chosen by a transparent rule, other smaller corporate actions may remain, and dividends are not included. Confidence in the direction is moderate, not high. The common 2001-2020 window means the 2000 break for ASIANPAINT is outside the comparison rather than removed from it.

### 8.3 Cumulative raw price change

| Measure | ASIANPAINT | RELIANCE |
|---|---:|---:|
| First close (2000-01-03) | 381.65 | 251.70 |
| Last close (2021-04-30) | 2,536.40 | 1,994.50 |
| Raw cumulative price change | 564.59% | 692.41% |
| Raw price multiple | 6.65x | 7.92x |

These numbers are **not** reliable total investment returns. A 10-for-1-style price reset causes a large artificial decline in the raw series, so cumulative price change understates the economic performance of the affected company. For this reason no cumulative-return comparison chart is produced; the report shows raw values for transparency only and does not rank the companies on them.

### 8.4 Moving-average trends

| Indicator (2021-04-30) | ASIANPAINT | RELIANCE |
|---|---:|---:|
| Close | 2,536.40 | 1,994.50 |
| 20-day moving average | 2,579.86 | 1,963.37 |
| 50-day moving average | 2,479.52 | 2,038.96 |
| 200-day moving average | 2,261.66 | 2,051.01 |
| Share of days Close above 200-day MA | 71.30% | 59.52% |
| Share of days 50-day MA above 200-day MA | 71.79% | 60.14% |

At the end of the sample ASIANPAINT was below its 20-day average but above its 50-day and 200-day averages; RELIANCE was above its 20-day average but below its 50-day and 200-day averages. Over the full period ASIANPAINT spent a larger share of days above its 200-day average, consistent with a stronger long-term uptrend. Moving averages lag and are distorted near corporate actions.

## 9. Risk and Volatility Analysis

The annualization assumption is **252 trading days**: annualized volatility = daily standard deviation x sqrt(252).

| Measure | ASIANPAINT | RELIANCE |
|---|---:|---:|
| Raw annualized volatility | 35.49% | 38.15% |
| Break-excluded annualized volatility | 28.15% | 34.77% |
| Latest 20-day annualized volatility | 29.17% | 22.55% |
| Latest 50-day annualized volatility | 31.52% | 27.90% |
| Peak 20-day volatility (break-masked) | 121.22% | 125.70% |
| Peak 20-day date | 2003-08-29 | 2008-11-11 |
| Peak 50-day volatility (break-masked) | 77.39% | 96.28% |

Raw volatility is inflated by the corporate-action gaps. On the break-excluded basis RELIANCE is clearly more volatile. The largest ordinary volatility regimes were the 2008-2009 financial crisis for RELIANCE and the 2003 episode plus the 2020 COVID period for ASIANPAINT.

### 9.1 Maximum drawdown

| Measure | ASIANPAINT | RELIANCE |
|---|---:|---:|
| Raw maximum drawdown | -92.48% | -79.01% |
| Raw peak date | 2013-07-18 | 2008-01-14 |
| Raw trough date | 2013-08-28 | 2012-05-16 |
| Raw recovery date | Not observed | Not observed |
| Deepest segmented drawdown | -44.94% | -68.35% |

The raw drawdowns are **not comparable risk measures** because they cross corporate-action price resets. The segmented view is more informative: RELIANCE's 2008 crisis decline was a genuine and severe drawdown, while a large part of ASIANPAINT's raw maximum drawdown is the 2013 price reset.

| Company | Segment | Period | Max drawdown | Peak | Trough | Recovery | Days to recover |
|---|---:|---|---:|---|---|---|---:|
| ASIANPAINT | 1 | 2000-01-03 to 2000-08-01 | -27.54% | 2000-01-25 | 2000-05-22 | Not observed | Not observed |
| ASIANPAINT | 2 | 2000-08-02 to 2013-07-29 | -44.94% | 2008-06-11 | 2009-03-12 | 2009-07-22 | 132 |
| ASIANPAINT | 3 | 2013-07-30 to 2021-04-30 | -28.86% | 2016-10-13 | 2016-12-21 | 2017-09-11 | 264 |
| RELIANCE | 1 | 2000-01-03 to 2009-11-25 | -68.35% | 2008-01-14 | 2008-10-24 | Not observed | Not observed |
| RELIANCE | 2 | 2009-11-26 to 2017-09-06 | -40.15% | 2010-04-07 | 2012-05-16 | 2017-02-22 | 1,743 |
| RELIANCE | 3 | 2017-09-07 to 2021-04-30 | -45.09% | 2019-12-19 | 2020-03-23 | 2020-06-15 | 84 |

Segment recovery is measured only within the same segment. 'Not observed' means the price did not regain the prior segment peak before the next break or before the data ends. This is a sensitivity analysis, not a claim that the break dates are verified corporate actions.

### 9.2 Risk-return comparison

| Measure | ASIANPAINT | RELIANCE |
|---|---:|---:|
| Break-excluded average annual return | 30.62% | 19.27% |
| Break-excluded annualized daily volatility | 28.15% | 34.77% |
| Deepest segmented drawdown | -44.94% | -68.35% |
| Observation | Higher typical return and lower volatility in this sensitivity view | Higher volatility and deeper 2008 crisis drawdown |

No Sharpe ratio is reported because the dataset contains no risk-free rate, dividend data, or transaction costs. The comparison is descriptive and should not be interpreted as a portfolio recommendation.

## 10. Company Comparison

| Dimension | ASIANPAINT | RELIANCE |
|---|---:|---:|
| Records | 5,306 | 5,306 |
| Average close | 1,247.41 | 1,011.32 |
| Median close | 889.47 | 938.27 |
| Average daily volume | 509,672 | 5,583,028 |
| Volume coefficient of variation | 1.67 | 0.89 |
| Raw cumulative price change | 564.59% | 692.41% |
| Raw annualized volatility | 35.49% | 38.15% |
| Break-excluded annualized volatility | 28.15% | 34.77% |
| Raw maximum drawdown | -92.48% | -79.01% |
| Deepest segmented drawdown | -44.94% | -68.35% |
| Positive full years | 16 / 21 | 13 / 21 |
| Best full year | 2009: 102.39% | 2007: 125.05% |
| Worst full year | 2013: -88.92% | 2008: -56.72% |

**Nominal price is not performance.** ASIANPAINT's higher average nominal price does not mean it was the better investment; RELIANCE's raw price multiple is higher, but both raw multiples are distorted by unadjusted corporate actions. The defensible comparison is percentage-based and risk-aware: ASIANPAINT shows the stronger typical annual return and lower break-excluded volatility, while RELIANCE shows much higher trading activity and a deeper genuine crisis drawdown. Neither result is a forecast.

## 11. Important Visualizations

| File | What it shows | Short interpretation |
|---|---|---|
| `visualizations/historical_price_comparison.png` | Closing price trend for both companies with likely corporate-action dates marked. | Shows long-term price paths and the structural breaks that make raw price ranking unsafe. |
| `visualizations/trading_volume_comparison.png` | Daily volume and 90-day average on a log scale. | RELIANCE is consistently more liquid, but ASIANPAINT's activity rises sharply after 2013. |
| `visualizations/annual_returns_comparison.png` | Calendar-year price returns as grouped bars. | Highlights strong years, the 2008 RELIANCE loss, the 2013 ASIANPAINT reset, and the partial 2021 year. |
| `visualizations/daily_returns_distribution.png` | Daily return histograms with the extreme tails clipped from the axis. | Returns are fat-tailed; the four structural declines dominate the raw distribution. |
| `visualizations/correlation_heatmap.png` | Price, volume, delivery, and return correlations by company. | OHLC fields are nearly redundant; volume is strongly linked to trades and delivery, weakly to returns. |
| `visualizations/moving_average_analysis.png` | Close price with 20-, 50-, and 200-day moving averages. | Shows trend regimes and how corporate actions create artificial moving-average jumps. |
| `visualizations/rolling_volatility_comparison.png` | 20- and 50-day rolling annualized volatility. | Reveals volatility clustering, especially RELIANCE in 2008 and ASIANPAINT in 2003/2020. |
| `visualizations/maximum_drawdown.png` | Raw drawdown and drawdown within corporate-action segments. | Separates the misleading raw drawdown from a more comparable sensitivity estimate. |

The earlier basic charts were reviewed. The record-count chart and the open-vs-close scatter were dropped because they add little new evidence (coverage is equal and Open-Close correlation is almost 1). The price-trend and yearly-performance ideas were retained and improved, and the volume comparison was retained. No cumulative return chart is included because it would be misleading without corporate-action adjustment.

## 12. Top Analytical Insights

### Insight 1: Equal coverage, but a partial final year

- **Finding and numerical evidence:** Each company has 5,306 records and 5,305 daily returns, from 2000-01-03 to 2021-04-30. 2021 has only 80 records per company.
- **Relevant period:** 2000-2021
- **Interpretation:** The panel is balanced, but 2021 annual figures are not comparable with full years.
- **Business/financial significance:** Comparisons are fair at the daily level; 2021 must be excluded from full-year averages.
- **Confidence:** High
- **Data limitation:** The last year ends in April, so it contains only part of the year.

### Insight 2: Nominal price is misleading

- **Finding and numerical evidence:** ASIANPAINT's average close is 1,247.41 versus 1,011.32 for RELIANCE, yet its median close is 889.47 versus 938.27. Raw cumulative price changes are 564.59% and 692.41%.
- **Relevant period:** Full period
- **Interpretation:** Average nominal price is driven by price level and corporate actions, not by shareholder return.
- **Business/financial significance:** Use percentage returns and risk metrics; do not rank companies by nominal price.
- **Confidence:** High on the numbers; low for any performance ranking
- **Data limitation:** No split/bonus adjustment factors or dividend data are included.

### Insight 3: RELIANCE dominates liquidity, but the gap narrowed

- **Finding and numerical evidence:** Average daily volume is 5,583,028 for RELIANCE versus 509,672 for ASIANPAINT, about 11x. The ratio falls from about 254x in 2000-2004 to about 6.9x in 2020-2021.
- **Relevant period:** 2000-2021, with period detail
- **Interpretation:** ASIANPAINT's share turnover grew dramatically, partly because a price reset increased the number of shares.
- **Business/financial significance:** Use Volume as the primary liquidity measure; avoid comparing share counts without split context.
- **Confidence:** High on volume counts; moderate on interpretation
- **Data limitation:** Share counts can change after splits, and Turnover is affected by a scaling anomaly.

### Insight 4: RELIANCE is more volatile on a comparable basis

- **Finding and numerical evidence:** Break-excluded annualized volatility is 34.77% for RELIANCE versus 28.15% for ASIANPAINT. Raw volatility is 38.15% versus 35.49%.
- **Relevant period:** 2000-2021
- **Interpretation:** RELIANCE's daily returns are more dispersed even after removing the four largest structural moves.
- **Business/financial significance:** Risk monitoring should use break-excluded volatility and stress periods, not raw volatility.
- **Confidence:** High for the sensitivity measure
- **Data limitation:** The -35% break threshold is a documented heuristic, not verified corporate-action data.

### Insight 5: RELIANCE had the deeper genuine drawdown

- **Finding and numerical evidence:** Raw maximum drawdowns are -92.48% for ASIANPAINT and -79.01% for RELIANCE. Within segments split at likely corporate actions, the deepest drawdowns are -44.94% and -68.35%.
- **Relevant period:** Raw: full period; segmented: the 2008 crisis within segment 1
- **Interpretation:** A large part of ASIANPAINT's raw drawdown is a price reset; RELIANCE's 2008 crisis decline remains severe in the segmented view.
- **Business/financial significance:** Raw drawdown must not be used as a risk ranking; the segmented view is more defensible.
- **Confidence:** High on raw numbers; moderate on segmented interpretation
- **Data limitation:** Segment boundaries are inferred from extreme returns, and recovery before the next break may be truncated.

### Insight 6: ASIANPAINT had stronger typical annual returns on a comparable basis

- **Finding and numerical evidence:** Excluding years containing structural breaks, ASIANPAINT's average annual return is 30.62% versus 19.27% for RELIANCE. ASIANPAINT also has more positive full years (16 vs 13).
- **Relevant period:** 2001-2020, excluding break years
- **Interpretation:** The evidence points to stronger typical price performance for ASIANPAINT, but not a reliable total-return conclusion.
- **Business/financial significance:** Present this as a sensitivity result, not an investment recommendation.
- **Confidence:** Moderate
- **Data limitation:** Other corporate actions, dividends, and taxes are not included; the excluded years affect the average.

### Insight 7: The two stocks are only weakly correlated

- **Finding and numerical evidence:** The daily return correlation is 0.170. Correlation between close levels is 0.232.
- **Relevant period:** 2000-2021
- **Interpretation:** The companies often respond to different industry and stock-specific drivers.
- **Business/financial significance:** A two-stock portfolio could have benefited from diversification, but this is not a portfolio construction recommendation.
- **Confidence:** High for the measured period
- **Data limitation:** Correlation can change over time; unadjusted corporate actions may affect the estimate.

### Insight 8: Volume is linked to activity, not strongly to returns

- **Finding and numerical evidence:** Volume-Trades correlation is 0.893 for ASIANPAINT and 0.954 for RELIANCE. Volume-Daily Return correlation is only 0.033 and 0.059, while Volume-Absolute Return is 0.129 and 0.296.
- **Relevant period:** Available Trades/Delivery period; full return period
- **Interpretation:** High-volume days are somewhat more likely to be large-move days, especially for RELIANCE, but volume does not predict direction.
- **Business/financial significance:** Treat volume as a liquidity and activity indicator, not a directional signal.
- **Confidence:** Moderate
- **Data limitation:** Trades and delivery fields have large historical gaps; correlation is not causation.

### Insight 9: Trading activity changed structurally

- **Finding and numerical evidence:** ASIANPAINT's average volume rose from 20,686 in 2000-2004 to 2,346,435 in 2020-2021. RELIANCE rose from 5,247,470 to 16,149,896. The volume distribution is heavy-tailed: CV is 1.67 for ASIANPAINT and 0.89 for RELIANCE.
- **Relevant period:** 2000-2021
- **Interpretation:** Liquidity and market participation increased substantially over the period, with very large spike days.
- **Business/financial significance:** Monitor structural changes in volume separately from price performance.
- **Confidence:** High on the counts; moderate on cause
- **Data limitation:** Splits, index inclusion, and market-wide changes are plausible but not verified in this file.

### Insight 10: Volatility is regime-dependent

- **Finding and numerical evidence:** The break-masked 50-day volatility peaks at 77.39% for ASIANPAINT and 96.28% for RELIANCE. RELIANCE's peak occurs in the 2008-2009 crisis; ASIANPAINT's occurs in 2003, with a second stress period in 2020.
- **Relevant period:** 2003, 2008-2009, 2020
- **Interpretation:** Risk is not constant: crisis periods produce much higher volatility than calm periods.
- **Business/financial significance:** Use rolling volatility and drawdown monitoring; do not assume a single historical volatility applies at all times.
- **Confidence:** Moderate to high
- **Data limitation:** The chart masks four structural returns; genuine volatility may still be understated around those dates.

## 13. Actionable Recommendations

| Area | What the evidence shows | Suggested action | Additional information needed |
|---|---|---|---|
| Corporate actions | Raw prices contain four declines below -35%, making cumulative returns and drawdowns unreliable. | Obtain verified split/bonus adjustment factors and rebuild returns, volatility, and drawdowns on adjusted prices. | Exchange corporate-action history and adjustment factors. |
| Turnover anomaly | Turnover is about 100,000x Volume x VWAP. | Exclude Turnover from liquidity and traded-value comparisons until units are confirmed. | Source-data documentation and reconciliation. |
| Missing activity data | 5,700 Trades and 1,023 Deliverable Volume values are missing. | Report activity metrics only for their valid periods; do not zero-fill; improve historical data capture. | Exchange archives or vendor backfill. |
| Delivery inconsistencies | 6 records have deliverable volume above volume and 17 have percentage mismatches. | Validate delivery fields against an independent source before using them for liquidity or ownership analysis. | Trade-level and depository data. |
| Volatility monitoring | Volatility clusters around 2003, 2008-2009, and 2020. | Use rolling volatility and drawdown dashboards; flag regime changes rather than relying on full-period averages. | Higher-frequency data and market-index context. |
| Comparison practice | Nominal price and raw cumulative price change are misleading. | Use percentage returns, break-excluded volatility, and segmented drawdowns for company comparison. | Adjusted price series and risk-free rate. |
| Partial-year handling | 2021 contains only 80 records per company. | Exclude 2021 from full-year averages and label it clearly in any chart or table. | Complete 2021 data if a later extract becomes available. |
| Anomalous record | 1 Last price lies outside the daily high-low range. | Keep the record but use Close for return calculations; investigate if Last is required for a specific use case. | Exchange tick or trade data for 2000-10-13. |

These are data-quality and analytical actions only. They are **not** buy, sell, or hold recommendations. Historical performance does not predict future returns.

### Evidence classification

- **Data-driven findings:** row counts, averages, quartiles, correlations, volatility, drawdowns, and volume totals reported above.
- **Analytical interpretations:** RELIANCE is more volatile on a break-excluded basis; ASIANPAINT shows stronger typical annual price returns; the volume gap narrowed.
- **Suggested actions:** corporate-action adjustment, turnover reconciliation, missing-data improvement, and risk monitoring.
- **Unverified explanations:** the exact causes of the four structural declines, the Turnover unit, and whether smaller corporate actions remain in the series.

## 14. Data Limitations

- **Unadjusted corporate actions are the largest limitation.** Raw returns, cumulative returns, annual returns, moving averages, volatility, and drawdowns are distorted around the four identified breaks.
- **No dividends or total-return data.** All performance figures are price-only.
- **No verified adjustment factors.** The segmented analysis is a sensitivity check, not a substitute for adjusted prices.
- **Missing activity fields.** Trades are unavailable before mid-2011; Deliverable Volume and %Deliverble are fully missing for 2000-2001 and have isolated gaps later.
- **Delivery inconsistencies.** Six records have Deliverable Volume above Volume, and seventeen have percentage inconsistencies.
- **Turnover scaling anomaly.** Turnover cannot be used for absolute traded-value comparisons.
- **One anomalous Last price.** It does not affect the Close-based analysis but prevents unrestricted use of Last.
- **Partial 2021.** The final year ends on 2021-04-30.
- **Two-company sample.** Results describe these two stocks only; they are not a market-wide study.
- **Survivorship and selection bias.** Both companies are well-known large caps that survived the period.
- **No risk-free rate, taxes, transaction costs, or inflation adjustment.** No Sharpe ratio or real-return conclusion is possible.
- **Correlation is not causation.** Volume, price, and volatility relationships are descriptive.
- **The -35% break threshold is heuristic.** It identifies likely structural events but does not prove a corporate action.

## 15. Final Conclusion

The project confirms that the dataset is structurally clean: 10,612 records, 5,306 per company, no duplicates, no invalid dates, complete OHLCV fields, and no core OHLC violations. Cleaning preserved every valid record and left genuine historical gaps visible.

The advanced analysis shows two different historical profiles. RELIANCE was the more heavily traded stock and the more volatile stock after likely corporate-action breaks were isolated; it also suffered the deeper genuine drawdown in 2008. ASIANPAINT had the higher nominal average price and, on a break-excluded price-only basis, the stronger typical annual return and lower volatility. The two return series were only weakly correlated.

Those conclusions are **conditional**, not definitive. The source prices are unadjusted, dividends are absent, and several activity fields have major historical gaps. The correct next step is to obtain verified corporate-action adjustment factors and better activity data, then repeat the return, volatility, and drawdown analysis. Until then, the project supports data quality assessment, descriptive comparison, liquidity analysis, and risk-awareness - not an investment recommendation or a claim that historical performance will continue.
