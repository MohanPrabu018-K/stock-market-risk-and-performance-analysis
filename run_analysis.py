"""
Complete Stock Market Analysis
==============================
Project: RELIANCE + ASIANPAINT historical stock market analysis

This single script:
1. Loads and validates the original CSV (never modifies it).
2. Cleans and preprocesses the data.
3. Saves cleaned_stock_market_data.csv.
4. Calculates descriptive, statistical, financial, volatility, and risk metrics.
5. Creates eight essential charts inside visualizations/.
6. Writes FINAL_STOCK_MARKET_ANALYSIS_REPORT.md.

Run:
    python run_analysis.py

Dependencies:
    pandas, numpy, matplotlib, seaborn
"""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path

import matplotlib
matplotlib.use("Agg")

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter, PercentFormatter
import numpy as np
import pandas as pd
import seaborn as sns

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
INPUT_FILE = BASE_DIR / "RELIANCE_plus_ASIANPAINT_historical_data.csv"
CLEANED_FILE = BASE_DIR / "cleaned_stock_market_data.csv"
REPORT_FILE = BASE_DIR / "FINAL_STOCK_MARKET_ANALYSIS_REPORT.md"
CHART_DIR = BASE_DIR / "visualizations"
CHART_DIR.mkdir(exist_ok=True)

COMPANIES = ["ASIANPAINT", "RELIANCE"]
COLORS = {"RELIANCE": "#1f4e79", "ASIANPAINT": "#c55a11"}
TRADING_DAYS = 252
BREAK_THRESHOLD = -0.35  # used only to flag likely structural/corporate-action days
DPI = 160

PRICE_COLUMNS = ["Prev Close", "Open", "High", "Low", "Last", "Close", "VWAP"]
NUMERIC_COLUMNS = [
    "Prev Close", "Open", "High", "Low", "Last", "Close", "VWAP",
    "Volume", "Turnover", "Trades", "Deliverable Volume", "%Deliverble",
]

sns.set_theme(style="whitegrid", context="notebook")
plt.rcParams.update({
    "figure.facecolor": "white",
    "axes.facecolor": "#fbfbfb",
    "axes.titlesize": 15,
    "axes.titleweight": "bold",
    "axes.labelsize": 11.5,
    "xtick.labelsize": 9.5,
    "ytick.labelsize": 9.5,
    "legend.fontsize": 9.5,
    "legend.title_fontsize": 9.5,
    "axes.edgecolor": "#cccccc",
    "grid.color": "#e3e3e3",
    "grid.linewidth": 0.8,
})


# ---------------------------------------------------------------------------
# Small formatting helpers
# ---------------------------------------------------------------------------
def section(title: str) -> None:
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)


def fnum(value: float, digits: int = 2) -> str:
    return f"{value:,.{digits}f}"


def fpct(value: float, digits: int = 2, signed: bool = False) -> str:
    """Format a decimal fraction as a percentage."""
    if value is None or pd.isna(value):
        return "Not observed"
    pattern = f"{{:+,.{digits}f}}%" if signed else f"{{:,.{digits}f}}%"
    return pattern.format(value * 100)


def fdate(value) -> str:
    if value is None or pd.isna(value):
        return "Not observed"
    if hasattr(value, "date"):
        return value.date().isoformat()
    return str(value)


def md_table(headers, rows, align=None) -> str:
    """Create a simple Markdown table without extra dependencies."""
    if align is None:
        align = ["---"] * len(headers)
    lines = [
        "| " + " | ".join(str(h) for h in headers) + " |",
        "|" + "|".join(align) + "|",
    ]
    for row in rows:
        lines.append("| " + " | ".join(str(v) for v in row) + " |")
    return "\n".join(lines)


def fmt_volume(value: float) -> str:
    if value >= 1_000_000:
        return f"{value / 1_000_000:.1f}M"
    if value >= 1_000:
        return f"{value / 1_000:.1f}K"
    return f"{value:,.0f}"


# ---------------------------------------------------------------------------
# STEP 1: Load, clean, validate, and save
# ---------------------------------------------------------------------------
def load_and_clean() -> tuple[pd.DataFrame, dict]:
    section("STEP 1: LOAD, CLEAN, AND VALIDATE DATA")

    original_hash = sha256(INPUT_FILE.read_bytes()).hexdigest()
    raw = pd.read_csv(INPUT_FILE)
    df = raw.copy()

    audit = {
        "original_rows": len(raw),
        "original_cols": raw.shape[1],
        "original_dtypes": raw.dtypes.astype(str).to_dict(),
        "original_hash": original_hash,
    }

    print(f"Original dataset: {len(raw):,} rows x {raw.shape[1]} columns")
    print(f"Companies: {sorted(raw['Symbol'].dropna().unique())}")
    print(f"Duplicate rows: {int(raw.duplicated().sum())}")
    print("Missing values:")
    print(raw.isna().sum().to_string())

    # Exact duplicates: retained records are never removed unless truly duplicated.
    duplicates_before = int(df.duplicated().sum())
    df = df.drop_duplicates().copy()
    audit["duplicates_removed"] = duplicates_before - int(df.duplicated().sum())
    print(f"Duplicate rows removed: {audit['duplicates_removed']}")

    # Text standardisation.
    text_before = df[["Symbol", "Series"]].copy()
    for column in ["Symbol", "Series"]:
        df[column] = df[column].astype("string").str.strip().str.upper()
    audit["text_cells_changed"] = int(sum(
        (text_before[c].astype("string") != df[c]).sum() for c in ["Symbol", "Series"]
    ))

    # Date parsing.
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    audit["invalid_dates"] = int(df["Date"].isna().sum())

    # Numeric coercion.
    coerced = 0
    for column in NUMERIC_COLUMNS:
        before_missing = int(df[column].isna().sum())
        df[column] = pd.to_numeric(df[column], errors="coerce")
        coerced += int(df[column].isna().sum()) - before_missing
    audit["coerced_values"] = coerced

    # Price and OHLC checks.
    audit["zero_negative_prices"] = int(
        sum((df[c] <= 0).sum() for c in PRICE_COLUMNS)
    )
    high_bad = df["High"] < df[["Open", "Low", "Close"]].max(axis=1)
    low_bad = df["Low"] > df[["Open", "High", "Close"]].min(axis=1)
    last_bad = (df["Last"] > df["High"]) | (df["Last"] < df["Low"])
    audit["high_violations"] = int(high_bad.sum())
    audit["low_violations"] = int(low_bad.sum())
    audit["last_anomaly"] = df.loc[
        last_bad, ["Date", "Symbol", "Last", "High", "Low"]
    ].copy()

    audit["negative_activity"] = int(
        sum((df[c] < 0).sum() for c in [
            "Volume", "Turnover", "Trades", "Deliverable Volume"
        ])
    )
    audit["pct_outside"] = int(
        ((df["%Deliverble"] < 0) | (df["%Deliverble"] > 1)).sum()
    )

    # Missing-value audit.
    audit["missing"] = df.isna().sum().to_dict()
    audit["missing_by_company"] = (
        df.groupby("Symbol")[NUMERIC_COLUMNS]
        .agg(lambda series: int(series.isna().sum()))
        .T
    )
    audit["trades_available"] = int(df["Trades"].notna().sum())
    audit["deliverable_available"] = int(df["Deliverable Volume"].notna().sum())
    audit["trades_first_available"] = df.loc[df["Trades"].notna(), "Date"].min()
    audit["deliverable_first_available"] = (
        df.loc[df["Deliverable Volume"].notna(), "Date"].min()
    )

    # Source inconsistencies.
    audit["deliverable_gt"] = int(
        (df["Deliverable Volume"] > df["Volume"]).sum()
    )
    pct_mismatch = (
        (df["%Deliverble"] - df["Deliverable Volume"] / df["Volume"]).abs() > 0.01
    )
    audit["pct_mismatch"] = int(pct_mismatch.sum())
    audit["turnover_ratio"] = float(
        (df["Turnover"] / (df["Volume"] * df["VWAP"])).median()
    )

    # Final dtypes and ordering. Nullable Int64 keeps missing values visible.
    df["Volume"] = df["Volume"].astype("Int64")
    df["Trades"] = df["Trades"].astype("Int64")
    df["Deliverable Volume"] = df["Deliverable Volume"].astype("Int64")
    df["%Deliverble"] = df["%Deliverble"].astype("float64")
    for column in PRICE_COLUMNS:
        df[column] = df[column].astype("float64")
    df = df.sort_values(["Date", "Symbol"]).reset_index(drop=True)

    audit["final_rows"] = len(df)
    audit["final_cols"] = df.shape[1]
    audit["final_dtypes"] = df.dtypes.astype(str).to_dict()
    audit["companies"] = sorted(df["Symbol"].unique())

    assert audit["invalid_dates"] == 0, "Invalid dates remain"
    assert audit["high_violations"] == 0 and audit["low_violations"] == 0
    assert len(df) == len(raw) - audit["duplicates_removed"]
    assert int(df.duplicated().sum()) == 0
    assert set(df["Symbol"].unique()) == {"ASIANPAINT", "RELIANCE"}

    # Save cleaned data (different filename; original is untouched).
    df.to_csv(CLEANED_FILE, index=False, date_format="%Y-%m-%d")

    # Record-level integrity check against the original.
    original_check = raw.copy()
    for column in ["Symbol", "Series"]:
        original_check[column] = (
            original_check[column].astype("string").str.strip().str.upper()
        )
    original_check["Date"] = pd.to_datetime(original_check["Date"], errors="coerce")
    original_check = original_check.sort_values(["Date", "Symbol"]).reset_index(drop=True)

    for column in original_check.columns:
        if column == "Date":
            assert original_check[column].equals(df[column])
        elif column in ("Symbol", "Series"):
            assert (
                original_check[column].astype(str).equals(df[column].astype(str))
            )
        else:
            left = pd.to_numeric(original_check[column], errors="coerce").to_numpy(float)
            right = pd.to_numeric(df[column], errors="coerce").to_numpy(float)
            assert np.allclose(left, right, rtol=0, atol=1e-9, equal_nan=True)

    assert sha256(INPUT_FILE.read_bytes()).hexdigest() == original_hash
    audit["unchanged_original"] = True
    print("Record-level integrity check: PASS (all original values preserved)")
    print(f"Cleaned file saved: {CLEANED_FILE.name}")

    return df, audit


# ---------------------------------------------------------------------------
# STEP 2: Derived metrics and analysis
# ---------------------------------------------------------------------------
def add_derived_metrics(df: pd.DataFrame) -> pd.DataFrame:
    df = df.sort_values(["Date", "Symbol"]).reset_index(drop=True).copy()
    df["Daily_Return"] = df.groupby("Symbol")["Close"].pct_change()
    df["Year"] = df["Date"].dt.year
    df["Month"] = df["Date"].dt.to_period("M")

    # Extreme declines are flagged only for sensitivity analysis, not corrected.
    df["Extreme_Break"] = df["Daily_Return"] < BREAK_THRESHOLD
    df["Return_For_Vol"] = df["Daily_Return"].mask(df["Extreme_Break"])

    for window in (20, 50, 200):
        df[f"MA{window}"] = df.groupby("Symbol")["Close"].transform(
            lambda series: series.rolling(window, min_periods=window).mean()
        )
    for window in (20, 50):
        df[f"Vol{window}"] = df.groupby("Symbol")["Return_For_Vol"].transform(
            lambda series: series.rolling(window, min_periods=15).std()
            * np.sqrt(TRADING_DAYS)
        )
        df[f"Vol{window}_Raw"] = df.groupby("Symbol")["Daily_Return"].transform(
            lambda series: series.rolling(window, min_periods=15).std()
            * np.sqrt(TRADING_DAYS)
        )

    df["Raw_Drawdown"] = df.groupby("Symbol")["Close"].transform(
        lambda series: series / series.cummax() - 1
    )
    df["Segment"] = df.groupby("Symbol")["Extreme_Break"].cumsum()
    df["Seg_Drawdown"] = df.groupby(["Symbol", "Segment"])["Close"].transform(
        lambda series: series / series.cummax() - 1
    )
    return df


def annual_returns_wide(df: pd.DataFrame) -> pd.DataFrame:
    annual = (
        df.groupby(["Symbol", "Year"])["Close"]
        .agg(["first", "last"])
        .reset_index()
    )
    annual["Annual_Return"] = annual["last"] / annual["first"] - 1
    return annual.pivot(index="Year", columns="Symbol", values="Annual_Return")


def monthly_returns_long(df: pd.DataFrame) -> pd.DataFrame:
    monthly = (
        df.groupby(["Symbol", "Month"])["Close"]
        .agg(["first", "last"])
        .reset_index()
    )
    monthly["Monthly_Return"] = monthly["last"] / monthly["first"] - 1
    return monthly


def drawdown_details(group: pd.DataFrame) -> dict:
    group = group.sort_values("Date").reset_index(drop=True)
    peak = group["Close"].cummax()
    drawdown = group["Close"] / peak - 1
    trough_position = int(drawdown.idxmin())
    peak_value = float(peak.iloc[trough_position])
    peak_date = group.iloc[: trough_position + 1].loc[
        lambda frame: frame["Close"] == peak_value, "Date"
    ].iloc[-1]
    after = group.iloc[trough_position + 1:]
    recovered = after[after["Close"] >= peak_value]
    recovery_date = recovered["Date"].iloc[0] if len(recovered) else None
    recovery_days = (
        int((recovery_date - group.iloc[trough_position]["Date"]).days)
        if recovery_date is not None else None
    )
    return {
        "max_drawdown": float(drawdown.iloc[trough_position]),
        "peak_date": peak_date,
        "peak_close": peak_value,
        "trough_date": group.iloc[trough_position]["Date"],
        "trough_close": float(group.iloc[trough_position]["Close"]),
        "recovery_date": recovery_date,
        "recovery_days": recovery_days,
    }


def segment_drawdowns(group: pd.DataFrame) -> list[dict]:
    """Drawdowns within segments split at likely structural/corporate-action days."""
    group = group.sort_values("Date").reset_index(drop=True)
    break_positions = np.where(
        group["Daily_Return"].to_numpy() < BREAK_THRESHOLD
    )[0].tolist()
    segments = []
    start = 0
    for break_position in break_positions:
        segments.append(group.iloc[start:break_position])
        start = break_position  # break day starts the new segment at the new price level
    segments.append(group.iloc[start:])

    rows = []
    for number, segment in enumerate(segments, start=1):
        if len(segment) < 2:
            continue
        detail = drawdown_details(segment)
        detail.update({
            "segment": number,
            "start": segment["Date"].iloc[0],
            "end": segment["Date"].iloc[-1],
            "rows": len(segment),
        })
        rows.append(detail)
    return rows


def company_statistics(
    df: pd.DataFrame,
    annual: pd.DataFrame,
    monthly: pd.DataFrame,
) -> tuple[dict, pd.DataFrame, dict]:
    stats = {}
    break_rows = []
    raw_drawdowns = {}
    segment_rows = []

    for symbol, group in df.groupby("Symbol"):
        group = group.sort_values("Date").reset_index(drop=True)
        returns = group["Daily_Return"].dropna()
        ex_break = returns[returns >= BREAK_THRESHOLD]

        # Break events.
        break_mask = group["Daily_Return"] < BREAK_THRESHOLD
        previous_close = group["Close"].shift(1)
        for position in group.index[break_mask]:
            break_rows.append({
                "Date": group.loc[position, "Date"],
                "Symbol": symbol,
                "Previous Close": float(previous_close.loc[position]),
                "Close": float(group.loc[position, "Close"]),
                "Price Ratio": float(group.loc[position, "Close"] / previous_close.loc[position]),
                "Return": float(group.loc[position, "Daily_Return"]),
            })

        # Annual analysis.
        annual_series = annual[symbol].dropna()
        full_annual = annual_series.loc[annual_series.index <= 2020]
        break_years = set(
            group.loc[break_mask, "Date"].dt.year.tolist()
        )
        comparable_annual = annual_series.loc[
            (annual_series.index >= 2001)
            & (annual_series.index <= 2020)
            & (~annual_series.index.isin(break_years))
        ]

        # Monthly analysis, indexed by calendar month so best/worst labels are dates.
        monthly_series = (
            monthly.loc[monthly["Symbol"] == symbol]
            .set_index("Month")["Monthly_Return"]
        )

        # Raw and break-adjusted return statistics.
        ret_var = float(returns.var())
        ex_var = float(ex_break.var())

        # 3-sigma outliers (raw distribution).
        mean_return = float(returns.mean())
        std_return = float(returns.std())
        outliers = returns[(returns - mean_return).abs() > 3 * std_return]

        # Drawdowns.
        raw_dd = drawdown_details(group)
        raw_drawdowns[symbol] = raw_dd
        for row in segment_drawdowns(group):
            row["Symbol"] = symbol
            segment_rows.append(row)

        stats[symbol] = {
            "first_date": group["Date"].iloc[0],
            "last_date": group["Date"].iloc[-1],
            "first_close": float(group["Close"].iloc[0]),
            "last_close": float(group["Close"].iloc[-1]),
            "raw_cumulative_return": float(group["Close"].iloc[-1] / group["Close"].iloc[0] - 1),
            "raw_price_multiple": float(group["Close"].iloc[-1] / group["Close"].iloc[0]),
            "close_mean": float(group["Close"].mean()),
            "close_median": float(group["Close"].median()),
            "close_std": float(group["Close"].std()),
            "close_var": float(group["Close"].var()),
            "close_min": float(group["Close"].min()),
            "close_max": float(group["Close"].max()),
            "close_q1": float(group["Close"].quantile(0.25)),
            "close_q3": float(group["Close"].quantile(0.75)),
            "close_iqr": float(group["Close"].quantile(0.75) - group["Close"].quantile(0.25)),
            "close_skew": float(group["Close"].skew()),
            "close_kurt": float(group["Close"].kurt()),
            "volume_mean": float(group["Volume"].mean()),
            "volume_median": float(group["Volume"].median()),
            "volume_std": float(group["Volume"].std()),
            "volume_cv": float(group["Volume"].std() / group["Volume"].mean()),
            "volume_min": float(group["Volume"].min()),
            "volume_max": float(group["Volume"].max()),
            "volume_q1": float(group["Volume"].quantile(0.25)),
            "volume_q3": float(group["Volume"].quantile(0.75)),
            "volume_skew": float(group["Volume"].skew()),
            "volume_kurt": float(group["Volume"].kurt()),
            "trades_count": int(group["Trades"].notna().sum()),
            "trades_mean": float(group["Trades"].mean()),
            "trades_median": float(group["Trades"].median()),
            "deliverable_count": int(group["Deliverable Volume"].notna().sum()),
            "deliverable_mean": float(group["Deliverable Volume"].mean()),
            "deliverable_median": float(group["Deliverable Volume"].median()),
            "return_count": int(len(returns)),
            "return_mean": mean_return,
            "return_median": float(returns.median()),
            "return_std": std_return,
            "return_var": ret_var,
            "return_skew": float(returns.skew()),
            "return_kurt": float(returns.kurt()),
            "return_q1": float(returns.quantile(0.25)),
            "return_q3": float(returns.quantile(0.75)),
            "return_iqr": float(returns.quantile(0.75) - returns.quantile(0.25)),
            "return_p01": float(returns.quantile(0.01)),
            "return_p99": float(returns.quantile(0.99)),
            "return_min": float(returns.min()),
            "return_max": float(returns.max()),
            "positive_days": int((returns > 0).sum()),
            "negative_days": int((returns < 0).sum()),
            "flat_days": int((returns == 0).sum()),
            "extreme_break_days": int(break_mask.sum()),
            "exbreak_count": int(len(ex_break)),
            "exbreak_mean": float(ex_break.mean()),
            "exbreak_std": float(ex_break.std()),
            "exbreak_var": ex_var,
            "exbreak_skew": float(ex_break.skew()),
            "exbreak_kurt": float(ex_break.kurt()),
            "exbreak_q1": float(ex_break.quantile(0.25)),
            "exbreak_q3": float(ex_break.quantile(0.75)),
            "exbreak_iqr": float(ex_break.quantile(0.75) - ex_break.quantile(0.25)),
            "exbreak_p01": float(ex_break.quantile(0.01)),
            "exbreak_p99": float(ex_break.quantile(0.99)),
            "exbreak_min": float(ex_break.min()),
            "exbreak_max": float(ex_break.max()),
            "annualized_vol_raw": float(returns.std() * np.sqrt(TRADING_DAYS)),
            "annualized_vol_exbreak": float(ex_break.std() * np.sqrt(TRADING_DAYS)),
            "outliers_3sd": int(len(outliers)),
            "outlier_share": float(len(outliers) / len(returns)),
            "monthly_count": int(len(monthly_series)),
            "monthly_mean": float(monthly_series.mean()),
            "monthly_median": float(monthly_series.median()),
            "monthly_std": float(monthly_series.std()),
            "positive_months": int((monthly_series > 0).sum()),
            "negative_months": int((monthly_series < 0).sum()),
            "best_month": str(monthly_series.idxmax()),
            "best_month_return": float(monthly_series.max()),
            "worst_month": str(monthly_series.idxmin()),
            "worst_month_return": float(monthly_series.min()),
            "annual_count_full": int(len(full_annual)),
            "annual_positive": int((full_annual > 0).sum()),
            "annual_negative": int((full_annual < 0).sum()),
            "annual_mean": float(full_annual.mean()),
            "annual_median": float(full_annual.median()),
            "annual_std": float(full_annual.std()),
            "best_year": full_annual.idxmax(),
            "best_year_return": float(full_annual.max()),
            "worst_year": full_annual.idxmin(),
            "worst_year_return": float(full_annual.min()),
            "annual_2021": float(annual_series.loc[2021]),
            "break_years": sorted(break_years),
            "comparable_annual_count": int(len(comparable_annual)),
            "comparable_annual_mean": float(comparable_annual.mean()),
            "comparable_annual_median": float(comparable_annual.median()),
            "comparable_annual_std": float(comparable_annual.std()),
            "comparable_annual_min": float(comparable_annual.min()),
            "comparable_annual_max": float(comparable_annual.max()),
        }

    breaks = pd.DataFrame(break_rows).sort_values(["Date", "Symbol"]).reset_index(drop=True)
    segments = pd.DataFrame(segment_rows).sort_values(
        ["Symbol", "segment"]
    ).reset_index(drop=True)

    for symbol, group in df.groupby("Symbol"):
        stats[symbol]["drawdown"] = raw_drawdowns[symbol]

    return stats, breaks, segments


def correlation_analysis(df: pd.DataFrame) -> tuple[dict, float, dict]:
    corr_vars = [
        "Open", "High", "Low", "Close", "Volume", "Trades",
        "Deliverable Volume", "%Deliverble", "Daily_Return",
    ]
    matrices = {
        symbol: group[corr_vars].corr()
        for symbol, group in df.groupby("Symbol")
    }

    return_pivot = df.pivot(index="Date", columns="Symbol", values="Daily_Return")
    return_corr = float(return_pivot.corr().loc["ASIANPAINT", "RELIANCE"])

    relationships = {}
    for symbol, group in df.groupby("Symbol"):
        clean = group.dropna(subset=["Daily_Return"])
        relationships[symbol] = {
            "open_close": float(clean["Open"].corr(clean["Close"])),
            "high_low": float(clean["High"].corr(clean["Low"])),
            "volume_trades": float(clean["Volume"].corr(clean["Trades"])),
            "volume_deliverable": float(clean["Volume"].corr(clean["Deliverable Volume"])),
            "return_volume_pearson": float(clean["Daily_Return"].corr(clean["Volume"])),
            "return_volume_spearman": float(
                clean["Daily_Return"].corr(clean["Volume"], method="spearman")
            ),
            "abs_return_volume": float(clean["Daily_Return"].abs().corr(clean["Volume"])),
            "close_volume": float(clean["Close"].corr(clean["Volume"])),
            "close_trades": float(clean["Close"].corr(clean["Trades"])),
            "pct_deliverable_return": float(
                clean["%Deliverble"].corr(clean["Daily_Return"])
            ),
        }
    return matrices, return_corr, relationships


def time_based_analysis(df: pd.DataFrame) -> dict:
    yearly_avg_close = df.groupby(["Year", "Symbol"])["Close"].mean().unstack()
    yearly_avg_volume = df.groupby(["Year", "Symbol"])["Volume"].mean().unstack()

    period_rows = []
    for symbol, group in df.groupby("Symbol"):
        for start, end in [(2000, 2004), (2005, 2009), (2010, 2014),
                           (2015, 2019), (2020, 2021)]:
            value = group.loc[
                (group["Year"] >= start) & (group["Year"] <= end), "Volume"
            ].mean()
            period_rows.append({
                "Symbol": symbol,
                "Period": f"{start}-{end}",
                "Average Volume": float(value),
            })
    period_volume = pd.DataFrame(period_rows)

    month_of_year = []
    for symbol, group in df.groupby("Symbol"):
        monthly = (
            group.set_index("Date")["Close"].resample("ME")
            .agg(["first", "last"])
        )
        monthly["Return"] = monthly["last"] / monthly["first"] - 1
        monthly["MonthNumber"] = monthly.index.month
        avg_by_month = monthly.groupby("MonthNumber")["Return"].mean()
        for month, value in avg_by_month.items():
            month_of_year.append({
                "Symbol": symbol, "Month": int(month), "Average Return": float(value)
            })

    return {
        "yearly_avg_close": yearly_avg_close,
        "yearly_avg_volume": yearly_avg_volume,
        "period_volume": period_volume,
        "month_of_year": pd.DataFrame(month_of_year),
    }


def rolling_and_trend_analysis(df: pd.DataFrame) -> dict:
    result = {}
    for symbol, group in df.groupby("Symbol"):
        group = group.sort_values("Date")
        last = group.iloc[-1]
        rolling = {}
        for window in (20, 50):
            series = group.set_index("Date")[f"Vol{window}"]
            raw_series = group.set_index("Date")[f"Vol{window}_Raw"]
            rolling[window] = {
                "latest": float(series.iloc[-1]),
                "median": float(series.median()),
                "peak": float(series.max()),
                "peak_date": series.idxmax(),
                "raw_peak": float(raw_series.max()),
                "raw_peak_date": raw_series.idxmax(),
            }
        result[symbol] = {
            "last_close": float(last["Close"]),
            "ma20": float(last["MA20"]),
            "ma50": float(last["MA50"]),
            "ma200": float(last["MA200"]),
            "above_ma200_share": float((group["Close"] > group["MA200"]).mean()),
            "above_ma50_share": float((group["Close"] > group["MA50"]).mean()),
            "ma50_above_ma200_share": float((group["MA50"] > group["MA200"]).mean()),
            "rolling": rolling,
        }
    return result


# ---------------------------------------------------------------------------
# STEP 3: Charts
# ---------------------------------------------------------------------------
def save_chart(fig: plt.Figure, filename: str, note: str) -> None:
    fig.text(
        0.5, -0.015, note, ha="center", va="top", fontsize=8.3,
        color="#555555", wrap=True,
    )
    path = CHART_DIR / filename
    fig.savefig(path, dpi=DPI, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Saved: {path.relative_to(BASE_DIR)}")


def generate_charts(
    df: pd.DataFrame,
    annual: pd.DataFrame,
    breaks: pd.DataFrame,
    correlations: dict,
    trend: dict,
) -> None:
    section("STEP 3: CREATE VISUALIZATIONS")
    break_dates = sorted(breaks["Date"].unique())

    # 1. Historical price comparison.
    fig, ax = plt.subplots(figsize=(14, 7))
    for symbol in COMPANIES:
        data = df[df["Symbol"] == symbol]
        ax.plot(
            data["Date"], data["Close"], color=COLORS[symbol],
            linewidth=1.2, label=symbol,
        )
    for index, date in enumerate(break_dates):
        ax.axvline(
            date, color="#777777", linestyle=":", linewidth=1.0,
            alpha=0.65, label="Likely corporate action" if index == 0 else None,
        )
    ax.set_title("Historical Closing Price Comparison (Unadjusted, 2000-2021)")
    ax.set_xlabel("Trading Date")
    ax.set_ylabel("Closing Price (INR)")
    ax.xaxis.set_major_locator(mdates.YearLocator(2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.tick_params(axis="x", rotation=45)
    ax.legend(title="Series", loc="upper left")
    fig.tight_layout()
    save_chart(
        fig, "historical_price_comparison.png",
        "Raw unadjusted closes. Dotted lines mark one-day falls below -35%, "
        "likely corporate actions; they are not ordinary market losses.",
    )

    # 2. Trading volume comparison, log scale.
    fig, ax = plt.subplots(figsize=(14, 7))
    for symbol in COMPANIES:
        data = df[df["Symbol"] == symbol].set_index("Date")["Volume"].sort_index()
        ax.plot(
            data.index, data.values, color=COLORS[symbol],
            linewidth=0.55, alpha=0.25, label=f"{symbol} daily volume",
        )
        rolling = data.rolling(90, min_periods=30).mean()
        ax.plot(
            rolling.index, rolling.values, color=COLORS[symbol],
            linewidth=1.8, label=f"{symbol} 90-day average",
        )
    ax.set_yscale("log")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda value, _: fmt_volume(value)))
    ax.set_title("Trading Volume Comparison (Log Scale, 90-Day Rolling Average)")
    ax.set_xlabel("Trading Date")
    ax.set_ylabel("Trading Volume (shares, log scale)")
    ax.xaxis.set_major_locator(mdates.YearLocator(2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.tick_params(axis="x", rotation=45)
    ax.legend(title="Volume Series", loc="upper left", ncol=2)
    fig.tight_layout()
    save_chart(
        fig, "trading_volume_comparison.png",
        "Thin lines are daily volume; bold lines are 90-day averages. "
        "Share counts can shift after splits, so volume levels are not fully comparable over time.",
    )

    # 3. Annual price returns.
    annual_long = (
        annual.reset_index()
        .melt(id_vars="Year", var_name="Symbol", value_name="Annual Return")
        .dropna()
    )
    fig, ax = plt.subplots(figsize=(14, 7))
    sns.barplot(
        data=annual_long, x="Year", y="Annual Return", hue="Symbol",
        palette=COLORS, ax=ax,
    )
    ax.axhline(0, color="#333333", linewidth=1.0)
    ax.set_title("Year-wise Stock Performance: Annual Price Returns")
    ax.set_xlabel("Year")
    ax.set_ylabel("Annual Price Return")
    ax.yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
    year_values = sorted(annual_long["Year"].unique())
    ax.set_xticks(range(len(year_values)))
    ax.set_xticklabels(
        [f"{int(year)}*" if int(year) == 2021 else str(int(year))
         for year in year_values],
        rotation=45,
    )
    ax.legend(title="Company", loc="upper left")
    fig.tight_layout()
    save_chart(
        fig, "annual_returns_comparison.png",
        "Price-only calendar-year returns. *2021 is partial (Jan-Apr). "
        "Large negative bars coincide with likely corporate actions and are not genuine losses.",
    )

    # 4. Daily return distribution.
    returns_plot = df.dropna(subset=["Daily_Return"]).copy()
    outside = int(
        ((returns_plot["Daily_Return"] < -0.10) | (returns_plot["Daily_Return"] > 0.10)).sum()
    )
    clipped = returns_plot[returns_plot["Daily_Return"].between(-0.10, 0.10)]
    fig, ax = plt.subplots(figsize=(12, 7))
    sns.histplot(
        data=clipped, x="Daily_Return", hue="Symbol", bins=65,
        stat="percent", common_norm=False, element="step",
        fill=True, alpha=0.30, palette=COLORS, ax=ax,
    )
    ax.axvline(0, color="#333333", linewidth=0.9, linestyle="--")
    ax.set_title("Daily Return Distribution")
    ax.set_xlabel("Daily Return (clipped to -10% to +10%)")
    ax.set_ylabel("Share of Trading Days (%)")
    ax.xaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
    legend_handles = [
        Patch(facecolor=COLORS[symbol], edgecolor=COLORS[symbol],
              alpha=0.40, label=symbol)
        for symbol in COMPANIES
    ]
    ax.legend(handles=legend_handles, title="Company", loc="upper right")
    fig.tight_layout()
    save_chart(
        fig, "daily_returns_distribution.png",
        f"{outside} daily moves outside +/-10% are excluded from the plotted axis only. "
        "Full-sample statistics are reported; distributions are fat-tailed.",
    )

    # 5. Correlation heatmaps.
    fig, axes = plt.subplots(1, 2, figsize=(16, 7.2))
    for ax, symbol in zip(axes, COMPANIES):
        sns.heatmap(
            correlations[symbol], annot=True, fmt=".2f", cmap="coolwarm",
            vmin=-1, vmax=1, square=True, ax=ax,
            annot_kws={"size": 7},
            cbar_kws={"shrink": 0.72, "label": "Correlation coefficient"},
        )
        ax.set_title(f"{symbol}: Correlation Matrix")
        ax.set_xlabel("Variable")
        ax.set_ylabel("Variable")
        ax.tick_params(axis="x", rotation=45)
        ax.tick_params(axis="y", rotation=0)
    fig.suptitle("Correlation of Price, Volume, Delivery, and Return Variables",
                 fontsize=15, fontweight="bold")
    fig.tight_layout()
    save_chart(
        fig, "correlation_heatmap.png",
        "Pairwise correlations use available observations. Price levels are unadjusted; "
        "correlation measures association, not causation.",
    )

    # 6. Moving average analysis.
    fig, axes = plt.subplots(2, 1, figsize=(14, 10), sharex=True)
    for ax, symbol in zip(axes, COMPANIES):
        data = df[df["Symbol"] == symbol]
        ax.plot(data["Date"], data["Close"], color="#b0b0b0",
                linewidth=0.8, label="Close")
        ax.plot(data["Date"], data["MA20"], color="#2a7fb8",
                linewidth=1.1, label="20-day MA")
        ax.plot(data["Date"], data["MA50"], color="#d98c1f",
                linewidth=1.2, label="50-day MA")
        ax.plot(data["Date"], data["MA200"], color="#9b2226",
                linewidth=1.4, label="200-day MA")
        for date in break_dates:
            ax.axvline(date, color="#777777", linestyle=":", linewidth=0.9, alpha=0.55)
        ax.set_title(f"{symbol}: Close Price and Moving Averages")
        ax.set_ylabel("Price (INR)")
        ax.legend(ncol=4, loc="upper left")
    axes[-1].set_xlabel("Trading Date")
    axes[-1].xaxis.set_major_locator(mdates.YearLocator(2))
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    axes[-1].tick_params(axis="x", rotation=45)
    fig.tight_layout()
    save_chart(
        fig, "moving_average_analysis.png",
        "Moving averages lag price and are computed on unadjusted closes. "
        "Dotted lines mark likely corporate-action breaks that create artificial jumps.",
    )

    # 7. Rolling volatility comparison.
    fig, axes = plt.subplots(2, 1, figsize=(14, 9), sharex=True)
    for ax, window in zip(axes, (20, 50)):
        for symbol in COMPANIES:
            data = df[df["Symbol"] == symbol]
            ax.plot(
                data["Date"], data[f"Vol{window}"], color=COLORS[symbol],
                linewidth=1.2, label=symbol,
            )
        ax.set_title(f"{window}-Day Rolling Annualized Volatility")
        ax.set_ylabel("Annualized Volatility")
        ax.yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
        ax.set_ylim(bottom=0)
        ax.legend(title="Company", loc="upper right")
    axes[-1].set_xlabel("Trading Date")
    axes[-1].xaxis.set_major_locator(mdates.YearLocator(2))
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    axes[-1].tick_params(axis="x", rotation=45)
    fig.tight_layout()
    save_chart(
        fig, "rolling_volatility_comparison.png",
        "Annualized with sqrt(252). Four extreme returns below -35% are masked "
        "so corporate-action spikes do not hide ordinary volatility regimes.",
    )

    # 8. Raw and segmented drawdowns.
    fig, axes = plt.subplots(2, 1, figsize=(14, 9), sharex=True)
    for ax, column, title in [
        (axes[0], "Raw_Drawdown", "Raw Drawdown (Unadjusted, Corporate Actions Included)"),
        (axes[1], "Seg_Drawdown", "Drawdown Within Segments Split at Likely Corporate Actions"),
    ]:
        for symbol in COMPANIES:
            data = df[df["Symbol"] == symbol]
            ax.plot(data["Date"], data[column], color=COLORS[symbol],
                    linewidth=1.2, label=symbol)
            ax.fill_between(data["Date"], data[column], 0,
                            color=COLORS[symbol], alpha=0.10)
            trough_position = data[column].idxmin()
            trough_value = data.loc[trough_position, column]
            trough_date = data.loc[trough_position, "Date"]
            ax.scatter([trough_date], [trough_value], color=COLORS[symbol],
                       s=35, zorder=5)
            ax.annotate(
                fpct(trough_value), (trough_date, trough_value),
                textcoords="offset points", xytext=(8, -12),
                fontsize=9, color=COLORS[symbol], fontweight="bold",
            )
        for date in break_dates:
            ax.axvline(date, color="#777777", linestyle=":", linewidth=0.9, alpha=0.55)
        ax.set_title(title)
        ax.set_ylabel("Drawdown")
        ax.yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
        ax.set_ylim(-1.0, 0.04)
        ax.legend(title="Company", loc="lower left")
    axes[-1].set_xlabel("Trading Date")
    axes[-1].xaxis.set_major_locator(mdates.YearLocator(2))
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    axes[-1].tick_params(axis="x", rotation=45)
    fig.tight_layout()
    save_chart(
        fig, "maximum_drawdown.png",
        "Top panel is the literal unadjusted drawdown. Bottom panel resets at four "
        "likely corporate-action breaks; it is a sensitivity view, not adjusted market data.",
    )


# ---------------------------------------------------------------------------
# STEP 4: Build the final report
# ---------------------------------------------------------------------------
def build_report(df: pd.DataFrame, audit: dict, metrics: dict) -> str:
    stats = metrics["stats"]
    annual = metrics["annual"]
    monthly = metrics["monthly"]
    breaks = metrics["breaks"]
    segments = metrics["segments"]
    relationships = metrics["relationships"]
    return_corr = metrics["return_corr"]
    trend = metrics["trend"]
    time_data = metrics["time_data"]

    ap = stats["ASIANPAINT"]
    rel = stats["RELIANCE"]

    lines: list[str] = []
    add = lines.append

    add("# Final Stock Market Analysis Report")
    add("")
    add("**Companies:** RELIANCE and ASIANPAINT  ")
    add("**Dataset:** `RELIANCE_plus_ASIANPAINT_historical_data.csv`  ")
    add("**Analysis period:** 2000-01-03 to 2021-04-30  ")
    add("**Prepared by:** Automated, reproducible Python analysis  ")
    add("**Tools:** Pandas, NumPy, Matplotlib, Seaborn")
    add("")

    # 1. Executive summary
    add("## 1. Executive Summary")
    add("")
    add(
        f"The dataset contains **{audit['original_rows']:,} validated daily records** "
        f"for two companies, with **{ap['return_count']:,} daily return observations "
        f"per company**. Both companies have equal record coverage, but 2021 is a "
        "partial year ending in April. ASIANPAINT had the higher nominal average "
        f"closing price ({fpct(ap['close_mean'] / rel['close_mean'] - 1)} higher than "
        f"RELIANCE) while RELIANCE had roughly **11x** ASIANPAINT's average daily "
        "trading volume."
    )
    add("")
    add(
        "The most important analytical result is that **the raw prices are not "
        "corporate-action adjusted**. Four one-day declines below -35% dominate "
        "raw return, volatility, and drawdown statistics. After treating those dates "
        "as structural breaks, RELIANCE was more volatile "
        f"(annualized volatility **{fpct(rel['annualized_vol_exbreak'])}** vs "
        f"**{fpct(ap['annualized_vol_exbreak'])}**) and experienced the deeper "
        f"genuine drawdown (**{fpct(rel['drawdown']['max_drawdown'])}** raw; "
        f"**{fpct(segments.loc[segments['Symbol'] == 'RELIANCE', 'max_drawdown'].min())}** "
        "within segments), while ASIANPAINT showed stronger typical annual price "
        f"returns on a break-excluded basis (**{fpct(ap['comparable_annual_mean'])}** "
        f"vs **{fpct(rel['comparable_annual_mean'])}**). These are descriptive "
        "price-only results, not investment returns."
    )
    add("")
    add(
        "The project therefore supports comparative analysis of price behaviour, "
        "liquidity, volatility, and drawdowns, but **does not support a reliable "
        "long-term total-return ranking** until verified corporate-action adjustment "
        "factors are added."
    )
    add("")

    # 2. Objective
    add("## 2. Project Objective")
    add("")
    add(
        "The objective is to convert raw daily stock data into a clear, evidence-based "
        "analysis of two companies. The project covers data quality, exploratory "
        "statistics, return and risk measurement, comparative performance, "
        "visualization, and decision support. It deliberately avoids machine learning, "
        "price prediction, and buy/sell recommendations."
    )
    add("")

    # 3. Dataset description
    add("## 3. Dataset Description")
    add("")
    add(md_table(
        ["Property", "Value"],
        [
            ["Rows", f"{audit['final_rows']:,}"],
            ["Columns", f"{audit['final_cols']}"],
            ["Companies", "ASIANPAINT, RELIANCE"],
            ["Records per company", "5,306 each"],
            ["Series", "EQ"],
            ["Start date", fdate(df['Date'].min())],
            ["End date", fdate(df['Date'].max())],
            ["Full calendar years", "2000-2020"],
            ["Partial year", "2021 (80 records per company, Jan-Apr)"],
            ["Duplicates", "0"],
        ],
        ["---", "---"],
    ))
    add("")
    add(
        "The 15 columns are Date, Symbol, Series, Prev Close, Open, High, Low, Last, "
        "Close, VWAP, Volume, Turnover, Trades, Deliverable Volume, and %Deliverble. "
        "OHLCV fields are complete. Trades and deliverable fields contain genuine "
        "historical availability gaps."
    )
    add("")

    # 4. Data quality findings
    add("## 4. Data Quality Findings")
    add("")
    add(
        f"The audit found no duplicate rows, no invalid dates, no zero/negative "
        f"prices, and no core OHLC violations. It did find "
        f"**{audit['missing']['Trades']:,} missing Trades**, "
        f"**{audit['missing']['Deliverable Volume']:,} missing Deliverable Volume**, "
        f"and **{audit['missing']['%Deliverble']:,} missing %Deliverble** values, "
        f"plus **{audit['deliverable_gt']}** deliverable-volume contradictions, "
        f"**{audit['pct_mismatch']}** percentage inconsistencies, one anomalous Last "
        f"price, a turnover scaling factor of approximately "
        f"**{audit['turnover_ratio']:,.0f}x**, and four extreme one-day declines."
    )
    add("")
    quality_rows = [
        ["Missing `Trades`",
         f"{audit['missing']['Trades']:,} values; first usable date {fdate(audit['trades_first_available'])}",
         "Trade-count statistics, Volume-vs-Trades correlation, activity analysis before mid-2011",
         "Only for 2011-06 onward; not full period",
         "Retained as missing; no zero-fill; metrics labelled by availability"],
        ["Missing `Deliverable Volume` / `%Deliverble`",
         f"{audit['missing']['Deliverable Volume']:,} values; 2000-2001 fully missing, "
         f"with isolated gaps later; first usable date {fdate(audit['deliverable_first_available'])}",
         "Delivery ratios, delivery-volume correlations, delivery-based liquidity views",
         "Available from 2002-01-01 with gaps; not full period",
         "Retained as missing; no imputation"],
        ["Deliverable volume above traded volume",
         f"{audit['deliverable_gt']} records",
         "Reliability of delivery totals and delivery percentages",
         "Volume and Close remain usable; delivery totals are questionable",
         "Retained and flagged; not used for primary conclusions"],
        ["`%Deliverble` inconsistency",
         f"{audit['pct_mismatch']} records differ from Deliverable/Volume by over 1 pp",
         "Reported delivery percentage, delivery-ratio analysis",
         "Use only with caution; recompute ratio if needed",
         "Retained; no silent correction"],
        ["Turnover scaling",
         f"Turnover is about {audit['turnover_ratio']:,.0f}x Volume x VWAP",
         "Any turnover-based traded-value or liquidity comparison",
         "Turnover is not safe for absolute comparisons",
         "Excluded from primary analysis; Volume used instead"],
        ["Anomalous `Last` price",
         f"{len(audit['last_anomaly'])} record: {fdate(audit['last_anomaly'].iloc[0]['Date'])} "
         f"{audit['last_anomaly'].iloc[0]['Symbol']}",
         "Last-price-based returns",
         "Close and OHLC are usable; Last is not used",
         "Retained unchanged; documented"],
        ["Extreme one-day declines",
         f"{len(breaks)} records below -35%",
         "Returns, volatility, cumulative returns, annual returns, drawdowns",
         "Raw values are distorted; use only with explicit caveats",
         "Retained; raw and break-conscious sensitivity results reported"],
        ["Partial 2021",
         "80 records per company, ending 2021-04-30",
         "2021 annual return, annual volume, year-on-year comparisons",
         "Not comparable with full calendar years",
         "Labelled partial; excluded from full-year averages"],
    ]
    add(md_table(
        ["Issue", "Evidence", "Affected calculations", "Safe use?", "Handling"],
        quality_rows,
        ["---", "---", "---", "---", "---"],
    ))
    add("")
    add(
        "**Corporate-action limitation.** The four declines below -35% are "
        "ASIANPAINT on 2000-08-02 (-41.36%) and 2013-07-30 (-90.02%), and RELIANCE "
        "on 2009-11-26 (-51.53%) and 2017-09-07 (-50.28%). They are consistent with "
        "splits, bonus issues, or other structural events, but the file contains no "
        "adjustment factors. They are not described as genuine market losses, and "
        "no adjusted prices were invented."
    )
    add("")

    # 5. Cleaning summary
    add("## 5. Data Cleaning Summary")
    add("")
    add(md_table(
        ["Operation", "Result"],
        [
            ["Original rows", f"{audit['original_rows']:,}"],
            ["Final rows", f"{audit['final_rows']:,}"],
            ["Duplicate rows removed", f"{audit['duplicates_removed']}"],
            ["Rows dropped for missing values", "0"],
            ["Missing values imputed", "0"],
            ["Invalid dates", f"{audit['invalid_dates']}"],
            ["Values coerced to missing", f"{audit['coerced_values']}"],
            ["Zero/negative price values", f"{audit['zero_negative_prices']}"],
            ["Core OHLC violations", "0"],
            ["Record-level integrity check", "PASS - all original values preserved"],
            ["Original CSV unchanged", "Yes (SHA-256 checked)"],
        ],
        ["---", "---:"],
    ))
    add("")
    add(
        "Text fields were stripped and uppercased, Date was converted to datetime, "
        "market fields were converted with `pd.to_numeric(errors='coerce')`, prices "
        "were checked for logical consistency, and records were sorted by Date and "
        "Symbol. Volume, Trades, and Deliverable Volume use nullable `Int64` so "
        "whole-number values remain integers while genuine gaps remain visible. "
        "The original file was never modified."
    )
    add("")

    # 6. EDA
    add("## 6. Exploratory Data Analysis")
    add("")
    add("### 6.1 Price and trading activity")
    add("")
    add(md_table(
        ["Metric", "ASIANPAINT", "RELIANCE"],
        [
            ["Average close (INR)", fnum(ap["close_mean"]), fnum(rel["close_mean"])],
            ["Median close (INR)", fnum(ap["close_median"]), fnum(rel["close_median"])],
            ["Close standard deviation (INR)", fnum(ap["close_std"]), fnum(rel["close_std"])],
            ["Close variance (INR squared)", fnum(ap["close_var"]), fnum(rel["close_var"])],
            ["Close minimum (INR)", fnum(ap["close_min"]), fnum(rel["close_min"])],
            ["Close maximum (INR)", fnum(ap["close_max"]), fnum(rel["close_max"])],
            ["Close Q1 (INR)", fnum(ap["close_q1"]), fnum(rel["close_q1"])],
            ["Close Q3 (INR)", fnum(ap["close_q3"]), fnum(rel["close_q3"])],
            ["Close IQR (INR)", fnum(ap["close_iqr"]), fnum(rel["close_iqr"])],
            ["Close skewness", fnum(ap["close_skew"], 3), fnum(rel["close_skew"], 3)],
            ["Close excess kurtosis", fnum(ap["close_kurt"], 3), fnum(rel["close_kurt"], 3)],
            ["Average daily volume", fnum(ap["volume_mean"], 0), fnum(rel["volume_mean"], 0)],
            ["Median daily volume", fnum(ap["volume_median"], 0), fnum(rel["volume_median"], 0)],
            ["Volume coefficient of variation", fnum(ap["volume_cv"], 3), fnum(rel["volume_cv"], 3)],
            ["Average Trades (available period)", fnum(ap["trades_mean"], 0), fnum(rel["trades_mean"], 0)],
            ["Average Deliverable Volume (available period)", fnum(ap["deliverable_mean"], 0), fnum(rel["deliverable_mean"], 0)],
        ],
        ["---", "---:", "---:"],
    ))
    add("")
    add(
        "Both price distributions are right-skewed because the series trend upward and "
        "because structural breaks interrupt the level. Volume is much more dispersed "
        f"than price: ASIANPAINT's volume coefficient of variation is "
        f"**{fnum(ap['volume_cv'], 2)}**, versus **{fnum(rel['volume_cv'], 2)}** for "
        "RELIANCE. Mean volume is above median volume for both, confirming a long "
        "right tail of high-activity days."
    )
    add("")
    add("### 6.2 Year-wise average closing price (selected years)")
    add("")
    selected_years = [2000, 2005, 2010, 2015, 2020, 2021]
    yearly = time_data["yearly_avg_close"]
    add(md_table(
        ["Year", "ASIANPAINT (INR)", "RELIANCE (INR)"],
        [
            [str(year), fnum(yearly.loc[year, "ASIANPAINT"]), fnum(yearly.loc[year, "RELIANCE"])]
            for year in selected_years
        ],
        ["---", "---:", "---:"],
    ))
    add("")
    add(
        "ASIANPAINT's nominal average price rose strongly into 2012-2013, then fell "
        "after the 2013 structural break; RELIANCE peaked in 2008 and recovered more "
        "gradually. 2021 is partial and should not be compared directly with full years."
    )
    add("")
    add("### 6.3 Trading volume by period")
    add("")
    period = time_data["period_volume"]
    periods = ["2000-2004", "2005-2009", "2010-2014", "2015-2019", "2020-2021"]
    ap_start_volume = float(period.loc[
        (period["Symbol"] == "ASIANPAINT") & (period["Period"] == "2000-2004"),
        "Average Volume",
    ].iloc[0])
    ap_end_volume = float(period.loc[
        (period["Symbol"] == "ASIANPAINT") & (period["Period"] == "2020-2021"),
        "Average Volume",
    ].iloc[0])
    rel_start_volume = float(period.loc[
        (period["Symbol"] == "RELIANCE") & (period["Period"] == "2000-2004"),
        "Average Volume",
    ].iloc[0])
    rel_end_volume = float(period.loc[
        (period["Symbol"] == "RELIANCE") & (period["Period"] == "2020-2021"),
        "Average Volume",
    ].iloc[0])
    period_rows = []
    for period_name in periods:
        ap_value = period.loc[
            (period["Symbol"] == "ASIANPAINT") & (period["Period"] == period_name),
            "Average Volume",
        ].iloc[0]
        rel_value = period.loc[
            (period["Symbol"] == "RELIANCE") & (period["Period"] == period_name),
            "Average Volume",
        ].iloc[0]
        period_rows.append([
            period_name, fnum(ap_value, 0), fnum(rel_value, 0),
            f"{rel_value / ap_value:.1f}x",
        ])
    add(md_table(
        ["Period", "ASIANPAINT average volume", "RELIANCE average volume", "RELIANCE / ASIANPAINT"],
        period_rows,
        ["---", "---:", "---:", "---:"],
    ))
    add("")
    add(
        f"ASIANPAINT's average volume increased from **{fnum(ap_start_volume, 0)}** "
        f"in 2000-2004 to **{fnum(ap_end_volume, 0)}** in 2020-2021, "
        "partly because a 10-for-1-style price reset increases the number of shares "
        "traded. RELIANCE's volume also rose, especially after 2017, but its growth was "
        "much smaller. The volume gap narrowed from roughly 254x in 2000-2004 to about "
        "6.9x in 2020-2021."
    )
    add("")
    add("### 6.4 Monthly return summary")
    add("")
    add(md_table(
        ["Metric", "ASIANPAINT", "RELIANCE"],
        [
            ["Months observed", f"{ap['monthly_count']}", f"{rel['monthly_count']}"],
            ["Positive months", f"{ap['positive_months']}", f"{rel['positive_months']}"],
            ["Negative months", f"{ap['negative_months']}", f"{rel['negative_months']}"],
            ["Average monthly return", fpct(ap["monthly_mean"]), fpct(rel["monthly_mean"])],
            ["Median monthly return", fpct(ap["monthly_median"]), fpct(rel["monthly_median"])],
            ["Monthly standard deviation", fpct(ap["monthly_std"]), fpct(rel["monthly_std"])],
            ["Best month", f"{ap['best_month']}: {fpct(ap['best_month_return'])}",
             f"{rel['best_month']}: {fpct(rel['best_month_return'])}"],
            ["Worst month", f"{ap['worst_month']}: {fpct(ap['worst_month_return'])}",
             f"{rel['worst_month']}: {fpct(rel['worst_month_return'])}"],
        ],
        ["---", "---:", "---:"],
    ))
    add("")
    add(
        "The worst months are dominated by the flagged corporate-action dates and "
        "must not be interpreted as ordinary monthly losses. Calendar-month averages "
        "show no stable, high-confidence seasonal pattern; with only 22 observations "
        "per calendar month, apparent seasonality is weak evidence."
    )
    add("")

    # 7. Statistical analysis
    add("## 7. Statistical Analysis")
    add("")
    add("### 7.1 Daily return distribution")
    add("")
    add(md_table(
        ["Metric", "AP raw", "AP ex-break", "RELIANCE raw", "RELIANCE ex-break"],
        [
            ["Observations", f"{ap['return_count']:,}", f"{ap['exbreak_count']:,}",
             f"{rel['return_count']:,}", f"{rel['exbreak_count']:,}"],
            ["Mean", fpct(ap["return_mean"], 4), fpct(ap["exbreak_mean"], 4),
             fpct(rel["return_mean"], 4), fpct(rel["exbreak_mean"], 4)],
            ["Median", fpct(ap["return_median"], 4), fpct(ap["return_median"], 4),
             fpct(rel["return_median"], 4), fpct(rel["return_median"], 4)],
            ["Standard deviation", fpct(ap["return_std"], 4), fpct(ap["exbreak_std"], 4),
             fpct(rel["return_std"], 4), fpct(rel["exbreak_std"], 4)],
            ["Variance (% squared)", fnum(ap["return_var"] * 10000, 4),
             fnum(ap["exbreak_var"] * 10000, 4),
             fnum(rel["return_var"] * 10000, 4),
             fnum(rel["exbreak_var"] * 10000, 4)],
            ["Q1", fpct(ap["return_q1"], 3), fpct(ap["exbreak_q1"], 3),
             fpct(rel["return_q1"], 3), fpct(rel["exbreak_q1"], 3)],
            ["Q3", fpct(ap["return_q3"], 3), fpct(ap["exbreak_q3"], 3),
             fpct(rel["return_q3"], 3), fpct(rel["exbreak_q3"], 3)],
            ["IQR", fpct(ap["return_iqr"], 3), fpct(ap["exbreak_iqr"], 3),
             fpct(rel["return_iqr"], 3), fpct(rel["exbreak_iqr"], 3)],
            ["1st percentile", fpct(ap["return_p01"], 2), fpct(ap["exbreak_p01"], 2),
             fpct(rel["return_p01"], 2), fpct(rel["exbreak_p01"], 2)],
            ["99th percentile", fpct(ap["return_p99"], 2), fpct(ap["exbreak_p99"], 2),
             fpct(rel["return_p99"], 2), fpct(rel["exbreak_p99"], 2)],
            ["Minimum", fpct(ap["return_min"], 2), fpct(ap["exbreak_min"], 2),
             fpct(rel["return_min"], 2), fpct(rel["exbreak_min"], 2)],
            ["Maximum", fpct(ap["return_max"], 2), fpct(ap["exbreak_max"], 2),
             fpct(rel["return_max"], 2), fpct(rel["exbreak_max"], 2)],
            ["Skewness", fnum(ap["return_skew"], 3), fnum(ap["exbreak_skew"], 3),
             fnum(rel["return_skew"], 3), fnum(rel["exbreak_skew"], 3)],
            ["Excess kurtosis", fnum(ap["return_kurt"], 3), fnum(ap["exbreak_kurt"], 3),
             fnum(rel["return_kurt"], 3), fnum(rel["exbreak_kurt"], 3)],
            ["Annualized volatility", fpct(ap["annualized_vol_raw"]), fpct(ap["annualized_vol_exbreak"]),
             fpct(rel["annualized_vol_raw"]), fpct(rel["annualized_vol_exbreak"])],
        ],
        ["---", "---:", "---:", "---:", "---:"],
    ))
    add("")
    add(
        "Raw returns are extremely non-normal: ASIANPAINT has skewness "
        f"**{fnum(ap['return_skew'], 2)}** and excess kurtosis "
        f"**{fnum(ap['return_kurt'], 1)}**, while RELIANCE has "
        f"**{fnum(rel['return_skew'], 2)}** and **{fnum(rel['return_kurt'], 1)}**. "
        "After masking the four structural-break days, the distributions become much "
        "closer to ordinary equity return distributions, though still fat-tailed. "
        "The ex-break columns are a sensitivity check, not cleaned market data."
    )
    add("")
    add("### 7.2 Outlier analysis")
    add("")
    add(
        f"Using a simple 3-standard-deviation rule, ASIANPAINT has "
        f"**{ap['outliers_3sd']}** outliers ({fpct(ap['outlier_share'])} of days) and "
        f"RELIANCE has **{rel['outliers_3sd']}** ({fpct(rel['outlier_share'])}). "
        "Outliers were not deleted. The largest observations are the four structural "
        "declines plus genuine stress days such as the 2020 COVID sell-off. Outlier "
        "counts alone are not evidence of data errors."
    )
    add("")
    add("### 7.3 Correlation analysis")
    add("")
    ap_rel = relationships["ASIANPAINT"]
    rel_rel = relationships["RELIANCE"]
    add(md_table(
        ["Relationship", "ASIANPAINT", "RELIANCE", "Interpretation"],
        [
            ["Open vs Close", fnum(ap_rel["open_close"], 4), fnum(rel_rel["open_close"], 4),
             "Extremely strong same-day price relationship"],
            ["High vs Low", fnum(ap_rel["high_low"], 4), fnum(rel_rel["high_low"], 4),
             "Daily range fields move together"],
            ["Volume vs Trades", fnum(ap_rel["volume_trades"], 4), fnum(rel_rel["volume_trades"], 4),
             "Strong activity relationship, available period only"],
            ["Volume vs Deliverable Volume", fnum(ap_rel["volume_deliverable"], 4),
             fnum(rel_rel["volume_deliverable"], 4),
             "Strong delivery-activity relationship, available period only"],
            ["Volume vs Daily Return (Pearson)", fnum(ap_rel["return_volume_pearson"], 4),
             fnum(rel_rel["return_volume_pearson"], 4),
             "Weak linear relationship"],
            ["Volume vs Daily Return (Spearman)", fnum(ap_rel["return_volume_spearman"], 4),
             fnum(rel_rel["return_volume_spearman"], 4),
             "Weak rank relationship"],
            ["Volume vs Absolute Return", fnum(ap_rel["abs_return_volume"], 4),
             fnum(rel_rel["abs_return_volume"], 4),
             "Busier days tend to have somewhat larger moves"],
            ["Close vs Volume", fnum(ap_rel["close_volume"], 4),
             fnum(rel_rel["close_volume"], 4),
             "Weak to modest; affected by long-term trends"],
        ],
        ["---", "---:", "---:", "---"],
    ))
    add("")
    add(
        f"The two companies' daily returns have a **{fnum(return_corr, 3)}** correlation. "
        "This is a weak positive relationship: the stocks often move independently, "
        "which is relevant for diversification analysis. Correlation is not causation, "
        "and the estimate is based on unadjusted prices."
    )
    add("")

    # 8. Financial performance
    add("## 8. Financial Performance Analysis")
    add("")
    add("### 8.1 Annual returns")
    add("")
    annual_rows = []
    for year in annual.index:
        label = f"{int(year)}*" if int(year) == 2021 else str(int(year))
        annual_rows.append([
            label,
            fpct(annual.loc[year, "ASIANPAINT"], 2),
            fpct(annual.loc[year, "RELIANCE"], 2),
        ])
    add(md_table(["Year", "ASIANPAINT", "RELIANCE"], annual_rows, ["---", "---:", "---:"]))
    add("")
    add(
        "*2021 is partial (January-April). ASIANPAINT's 2013 figure contains its "
        "flagged -90.02% price reset, and RELIANCE's 2009 and 2017 figures also "
        "contain flagged breaks. RELIANCE's worst year, 2008, is the genuine "
        "financial-crisis decline, not a structural break. Annual returns are "
        "price-only and exclude dividends."
    )
    add("")
    add(
        f"Over full years 2000-2020, ASIANPAINT had **{ap['annual_positive']} positive "
        f"years out of {ap['annual_count_full']}** and RELIANCE had "
        f"**{rel['annual_positive']} out of {rel['annual_count_full']}**. "
        f"ASIANPAINT's best year was {ap['best_year']} ({fpct(ap['best_year_return'])}); "
        f"its worst was {ap['worst_year']} ({fpct(ap['worst_year_return'])}, "
        f"corporate-action affected). RELIANCE's best year was {rel['best_year']} "
        f"({fpct(rel['best_year_return'])}); its worst was {rel['worst_year']} "
        f"({fpct(rel['worst_year_return'])})."
    )
    add("")
    add("### 8.2 Comparable annual performance")
    add("")
    add(md_table(
        ["Metric", "ASIANPAINT", "RELIANCE"],
        [
            ["Comparison window", "2001-2020", "2001-2020"],
            ["Break years removed from window", "2013", "2009, 2017"],
            ["Comparable full years", f"{ap['comparable_annual_count']}", f"{rel['comparable_annual_count']}"],
            ["Average annual return", fpct(ap["comparable_annual_mean"]), fpct(rel["comparable_annual_mean"])],
            ["Median annual return", fpct(ap["comparable_annual_median"]), fpct(rel["comparable_annual_median"])],
            ["Annual return standard deviation", fpct(ap["comparable_annual_std"]), fpct(rel["comparable_annual_std"])],
            ["Best comparable year", fpct(ap["comparable_annual_max"]), fpct(rel["comparable_annual_max"])],
            ["Worst comparable year", fpct(ap["comparable_annual_min"]), fpct(rel["comparable_annual_min"])],
        ],
        ["---", "---:", "---:"],
    ))
    add("")
    add(
        "On this break-excluded, price-only basis ASIANPAINT has the higher average "
        "annual return and lower annual-return volatility. This is **not** a total-return "
        "ranking: the excluded years are chosen by a transparent rule, other smaller "
        "corporate actions may remain, and dividends are not included. Confidence in "
        "the direction is moderate, not high. The common 2001-2020 window means the "
        "2000 break for ASIANPAINT is outside the comparison rather than removed from it."
    )
    add("")
    add("### 8.3 Cumulative raw price change")
    add("")
    add(md_table(
        ["Measure", "ASIANPAINT", "RELIANCE"],
        [
            ["First close (2000-01-03)", fnum(ap["first_close"]), fnum(rel["first_close"])],
            ["Last close (2021-04-30)", fnum(ap["last_close"]), fnum(rel["last_close"])],
            ["Raw cumulative price change", fpct(ap["raw_cumulative_return"]), fpct(rel["raw_cumulative_return"])],
            ["Raw price multiple", f"{fnum(ap['raw_price_multiple'], 2)}x", f"{fnum(rel['raw_price_multiple'], 2)}x"],
        ],
        ["---", "---:", "---:"],
    ))
    add("")
    add(
        "These numbers are **not** reliable total investment returns. A 10-for-1-style "
        "price reset causes a large artificial decline in the raw series, so cumulative "
        "price change understates the economic performance of the affected company. "
        "For this reason no cumulative-return comparison chart is produced; the report "
        "shows raw values for transparency only and does not rank the companies on them."
    )
    add("")
    add("### 8.4 Moving-average trends")
    add("")
    add(md_table(
        ["Indicator (2021-04-30)", "ASIANPAINT", "RELIANCE"],
        [
            ["Close", fnum(trend["ASIANPAINT"]["last_close"]), fnum(trend["RELIANCE"]["last_close"])],
            ["20-day moving average", fnum(trend["ASIANPAINT"]["ma20"]), fnum(trend["RELIANCE"]["ma20"])],
            ["50-day moving average", fnum(trend["ASIANPAINT"]["ma50"]), fnum(trend["RELIANCE"]["ma50"])],
            ["200-day moving average", fnum(trend["ASIANPAINT"]["ma200"]), fnum(trend["RELIANCE"]["ma200"])],
            ["Share of days Close above 200-day MA", fpct(trend["ASIANPAINT"]["above_ma200_share"]),
             fpct(trend["RELIANCE"]["above_ma200_share"])],
            ["Share of days 50-day MA above 200-day MA", fpct(trend["ASIANPAINT"]["ma50_above_ma200_share"]),
             fpct(trend["RELIANCE"]["ma50_above_ma200_share"])],
        ],
        ["---", "---:", "---:"],
    ))
    add("")
    add(
        "At the end of the sample ASIANPAINT was below its 20-day average but above "
        "its 50-day and 200-day averages; RELIANCE was above its 20-day average but "
        "below its 50-day and 200-day averages. Over the full period ASIANPAINT spent "
        "a larger share of days above its 200-day average, consistent with a stronger "
        "long-term uptrend. Moving averages lag and are distorted near corporate actions."
    )
    add("")

    # 9. Risk and volatility
    add("## 9. Risk and Volatility Analysis")
    add("")
    add("The annualization assumption is **252 trading days**: annualized volatility = "
         "daily standard deviation x sqrt(252).")
    add("")
    add(md_table(
        ["Measure", "ASIANPAINT", "RELIANCE"],
        [
            ["Raw annualized volatility", fpct(ap["annualized_vol_raw"]), fpct(rel["annualized_vol_raw"])],
            ["Break-excluded annualized volatility", fpct(ap["annualized_vol_exbreak"]), fpct(rel["annualized_vol_exbreak"])],
            ["Latest 20-day annualized volatility", fpct(trend["ASIANPAINT"]["rolling"][20]["latest"]),
             fpct(trend["RELIANCE"]["rolling"][20]["latest"])],
            ["Latest 50-day annualized volatility", fpct(trend["ASIANPAINT"]["rolling"][50]["latest"]),
             fpct(trend["RELIANCE"]["rolling"][50]["latest"])],
            ["Peak 20-day volatility (break-masked)", fpct(trend["ASIANPAINT"]["rolling"][20]["peak"]),
             fpct(trend["RELIANCE"]["rolling"][20]["peak"])],
            ["Peak 20-day date", fdate(trend["ASIANPAINT"]["rolling"][20]["peak_date"]),
             fdate(trend["RELIANCE"]["rolling"][20]["peak_date"])],
            ["Peak 50-day volatility (break-masked)", fpct(trend["ASIANPAINT"]["rolling"][50]["peak"]),
             fpct(trend["RELIANCE"]["rolling"][50]["peak"])],
        ],
        ["---", "---:", "---:"],
    ))
    add("")
    add(
        "Raw volatility is inflated by the corporate-action gaps. On the break-excluded "
        "basis RELIANCE is clearly more volatile. The largest ordinary volatility "
        "regimes were the 2008-2009 financial crisis for RELIANCE and the 2003 episode "
        "plus the 2020 COVID period for ASIANPAINT."
    )
    add("")
    add("### 9.1 Maximum drawdown")
    add("")
    add(md_table(
        ["Measure", "ASIANPAINT", "RELIANCE"],
        [
            ["Raw maximum drawdown", fpct(ap["drawdown"]["max_drawdown"]), fpct(rel["drawdown"]["max_drawdown"])],
            ["Raw peak date", fdate(ap["drawdown"]["peak_date"]), fdate(rel["drawdown"]["peak_date"])],
            ["Raw trough date", fdate(ap["drawdown"]["trough_date"]), fdate(rel["drawdown"]["trough_date"])],
            ["Raw recovery date", fdate(ap["drawdown"]["recovery_date"]), fdate(rel["drawdown"]["recovery_date"])],
            ["Deepest segmented drawdown",
             fpct(segments.loc[segments["Symbol"] == "ASIANPAINT", "max_drawdown"].min()),
             fpct(segments.loc[segments["Symbol"] == "RELIANCE", "max_drawdown"].min())],
        ],
        ["---", "---:", "---:"],
    ))
    add("")
    add(
        "The raw drawdowns are **not comparable risk measures** because they cross "
        "corporate-action price resets. The segmented view is more informative: "
        "RELIANCE's 2008 crisis decline was a genuine and severe drawdown, while a "
        "large part of ASIANPAINT's raw maximum drawdown is the 2013 price reset."
    )
    add("")
    segment_rows = []
    for row in segments.itertuples():
        segment_rows.append([
            row.Symbol,
            f"{row.segment}",
            f"{fdate(row.start)} to {fdate(row.end)}",
            fpct(row.max_drawdown),
            fdate(row.peak_date),
            fdate(row.trough_date),
            fdate(row.recovery_date),
            f"{int(row.recovery_days):,}" if pd.notna(row.recovery_days) else "Not observed",
        ])
    add(md_table(
        ["Company", "Segment", "Period", "Max drawdown", "Peak", "Trough", "Recovery", "Days to recover"],
        segment_rows,
        ["---", "---:", "---", "---:", "---", "---", "---", "---:"],
    ))
    add("")
    add(
        "Segment recovery is measured only within the same segment. 'Not observed' "
        "means the price did not regain the prior segment peak before the next break "
        "or before the data ends. This is a sensitivity analysis, not a claim that the "
        "break dates are verified corporate actions."
    )
    add("")
    add("### 9.2 Risk-return comparison")
    add("")
    add(md_table(
        ["Measure", "ASIANPAINT", "RELIANCE"],
        [
            ["Break-excluded average annual return", fpct(ap["comparable_annual_mean"]),
             fpct(rel["comparable_annual_mean"])],
            ["Break-excluded annualized daily volatility", fpct(ap["annualized_vol_exbreak"]),
             fpct(rel["annualized_vol_exbreak"])],
            ["Deepest segmented drawdown",
             fpct(segments.loc[segments["Symbol"] == "ASIANPAINT", "max_drawdown"].min()),
             fpct(segments.loc[segments["Symbol"] == "RELIANCE", "max_drawdown"].min())],
            ["Observation", "Higher typical return and lower volatility in this sensitivity view",
             "Higher volatility and deeper 2008 crisis drawdown"],
        ],
        ["---", "---:", "---:"],
    ))
    add("")
    add(
        "No Sharpe ratio is reported because the dataset contains no risk-free rate, "
        "dividend data, or transaction costs. The comparison is descriptive and should "
        "not be interpreted as a portfolio recommendation."
    )
    add("")

    # 10. Company comparison
    add("## 10. Company Comparison")
    add("")
    add(md_table(
        ["Dimension", "ASIANPAINT", "RELIANCE"],
        [
            ["Records", "5,306", "5,306"],
            ["Average close", fnum(ap["close_mean"]), fnum(rel["close_mean"])],
            ["Median close", fnum(ap["close_median"]), fnum(rel["close_median"])],
            ["Average daily volume", fnum(ap["volume_mean"], 0), fnum(rel["volume_mean"], 0)],
            ["Volume coefficient of variation", fnum(ap["volume_cv"], 2), fnum(rel["volume_cv"], 2)],
            ["Raw cumulative price change", fpct(ap["raw_cumulative_return"]), fpct(rel["raw_cumulative_return"])],
            ["Raw annualized volatility", fpct(ap["annualized_vol_raw"]), fpct(rel["annualized_vol_raw"])],
            ["Break-excluded annualized volatility", fpct(ap["annualized_vol_exbreak"]),
             fpct(rel["annualized_vol_exbreak"])],
            ["Raw maximum drawdown", fpct(ap["drawdown"]["max_drawdown"]),
             fpct(rel["drawdown"]["max_drawdown"])],
            ["Deepest segmented drawdown",
             fpct(segments.loc[segments["Symbol"] == "ASIANPAINT", "max_drawdown"].min()),
             fpct(segments.loc[segments["Symbol"] == "RELIANCE", "max_drawdown"].min())],
            ["Positive full years", f"{ap['annual_positive']} / {ap['annual_count_full']}",
             f"{rel['annual_positive']} / {rel['annual_count_full']}"],
            ["Best full year", f"{ap['best_year']}: {fpct(ap['best_year_return'])}",
             f"{rel['best_year']}: {fpct(rel['best_year_return'])}"],
            ["Worst full year", f"{ap['worst_year']}: {fpct(ap['worst_year_return'])}",
             f"{rel['worst_year']}: {fpct(rel['worst_year_return'])}"],
        ],
        ["---", "---:", "---:"],
    ))
    add("")
    add(
        "**Nominal price is not performance.** ASIANPAINT's higher average nominal "
        "price does not mean it was the better investment; RELIANCE's raw price "
        "multiple is higher, but both raw multiples are distorted by unadjusted "
        "corporate actions. The defensible comparison is percentage-based and "
        "risk-aware: ASIANPAINT shows the stronger typical annual return and lower "
        "break-excluded volatility, while RELIANCE shows much higher trading activity "
        "and a deeper genuine crisis drawdown. Neither result is a forecast."
    )
    add("")

    # 11. Visualizations
    add("## 11. Important Visualizations")
    add("")
    visualization_rows = [
        ["`visualizations/historical_price_comparison.png`",
         "Closing price trend for both companies with likely corporate-action dates marked.",
         "Shows long-term price paths and the structural breaks that make raw price ranking unsafe."],
        ["`visualizations/trading_volume_comparison.png`",
         "Daily volume and 90-day average on a log scale.",
         "RELIANCE is consistently more liquid, but ASIANPAINT's activity rises sharply after 2013."],
        ["`visualizations/annual_returns_comparison.png`",
         "Calendar-year price returns as grouped bars.",
         "Highlights strong years, the 2008 RELIANCE loss, the 2013 ASIANPAINT reset, and the partial 2021 year."],
        ["`visualizations/daily_returns_distribution.png`",
         "Daily return histograms with the extreme tails clipped from the axis.",
         "Returns are fat-tailed; the four structural declines dominate the raw distribution."],
        ["`visualizations/correlation_heatmap.png`",
         "Price, volume, delivery, and return correlations by company.",
         "OHLC fields are nearly redundant; volume is strongly linked to trades and delivery, weakly to returns."],
        ["`visualizations/moving_average_analysis.png`",
         "Close price with 20-, 50-, and 200-day moving averages.",
         "Shows trend regimes and how corporate actions create artificial moving-average jumps."],
        ["`visualizations/rolling_volatility_comparison.png`",
         "20- and 50-day rolling annualized volatility.",
         "Reveals volatility clustering, especially RELIANCE in 2008 and ASIANPAINT in 2003/2020."],
        ["`visualizations/maximum_drawdown.png`",
         "Raw drawdown and drawdown within corporate-action segments.",
         "Separates the misleading raw drawdown from a more comparable sensitivity estimate."],
    ]
    add(md_table(
        ["File", "What it shows", "Short interpretation"],
        visualization_rows,
        ["---", "---", "---"],
    ))
    add("")
    add(
        "The earlier basic charts were reviewed. The record-count chart and the "
        "open-vs-close scatter were dropped because they add little new evidence "
        "(coverage is equal and Open-Close correlation is almost 1). The price-trend "
        "and yearly-performance ideas were retained and improved, and the volume "
        "comparison was retained. No cumulative return chart is included because it "
        "would be misleading without corporate-action adjustment."
    )
    add("")

    # 12. Insights
    add("## 12. Top Analytical Insights")
    add("")

    insights = [
        (
            "Equal coverage, but a partial final year",
            f"Each company has 5,306 records and 5,305 daily returns, from 2000-01-03 "
            f"to 2021-04-30. 2021 has only 80 records per company.",
            "The panel is balanced, but 2021 annual figures are not comparable with full years.",
            "2000-2021",
            "Comparisons are fair at the daily level; 2021 must be excluded from full-year averages.",
            "High",
            "The last year ends in April, so it contains only part of the year.",
        ),
        (
            "Nominal price is misleading",
            f"ASIANPAINT's average close is {fnum(ap['close_mean'])} versus "
            f"{fnum(rel['close_mean'])} for RELIANCE, yet its median close is "
            f"{fnum(ap['close_median'])} versus {fnum(rel['close_median'])}. Raw cumulative "
            f"price changes are {fpct(ap['raw_cumulative_return'])} and "
            f"{fpct(rel['raw_cumulative_return'])}.",
            "Average nominal price is driven by price level and corporate actions, not by shareholder return.",
            "Full period",
            "Use percentage returns and risk metrics; do not rank companies by nominal price.",
            "High on the numbers; low for any performance ranking",
            "No split/bonus adjustment factors or dividend data are included.",
        ),
        (
            "RELIANCE dominates liquidity, but the gap narrowed",
            f"Average daily volume is {fnum(rel['volume_mean'], 0)} for RELIANCE versus "
            f"{fnum(ap['volume_mean'], 0)} for ASIANPAINT, about 11x. The ratio falls from "
            f"about 254x in 2000-2004 to about 6.9x in 2020-2021.",
            "ASIANPAINT's share turnover grew dramatically, partly because a price reset increased the number of shares.",
            "2000-2021, with period detail",
            "Use Volume as the primary liquidity measure; avoid comparing share counts without split context.",
            "High on volume counts; moderate on interpretation",
            "Share counts can change after splits, and Turnover is affected by a scaling anomaly.",
        ),
        (
            "RELIANCE is more volatile on a comparable basis",
            f"Break-excluded annualized volatility is {fpct(rel['annualized_vol_exbreak'])} for "
            f"RELIANCE versus {fpct(ap['annualized_vol_exbreak'])} for ASIANPAINT. Raw volatility "
            f"is {fpct(rel['annualized_vol_raw'])} versus {fpct(ap['annualized_vol_raw'])}.",
            "RELIANCE's daily returns are more dispersed even after removing the four largest structural moves.",
            "2000-2021",
            "Risk monitoring should use break-excluded volatility and stress periods, not raw volatility.",
            "High for the sensitivity measure",
            "The -35% break threshold is a documented heuristic, not verified corporate-action data.",
        ),
        (
            "RELIANCE had the deeper genuine drawdown",
            f"Raw maximum drawdowns are {fpct(ap['drawdown']['max_drawdown'])} for ASIANPAINT and "
            f"{fpct(rel['drawdown']['max_drawdown'])} for RELIANCE. Within segments split at likely "
            f"corporate actions, the deepest drawdowns are "
            f"{fpct(segments.loc[segments['Symbol'] == 'ASIANPAINT', 'max_drawdown'].min())} and "
            f"{fpct(segments.loc[segments['Symbol'] == 'RELIANCE', 'max_drawdown'].min())}.",
            "A large part of ASIANPAINT's raw drawdown is a price reset; RELIANCE's 2008 crisis decline remains severe in the segmented view.",
            "Raw: full period; segmented: the 2008 crisis within segment 1",
            "Raw drawdown must not be used as a risk ranking; the segmented view is more defensible.",
            "High on raw numbers; moderate on segmented interpretation",
            "Segment boundaries are inferred from extreme returns, and recovery before the next break may be truncated.",
        ),
        (
            "ASIANPAINT had stronger typical annual returns on a comparable basis",
            f"Excluding years containing structural breaks, ASIANPAINT's average annual return is "
            f"{fpct(ap['comparable_annual_mean'])} versus {fpct(rel['comparable_annual_mean'])} for "
            f"RELIANCE. ASIANPAINT also has more positive full years "
            f"({ap['annual_positive']} vs {rel['annual_positive']}).",
            "The evidence points to stronger typical price performance for ASIANPAINT, but not a reliable total-return conclusion.",
            "2001-2020, excluding break years",
            "Present this as a sensitivity result, not an investment recommendation.",
            "Moderate",
            "Other corporate actions, dividends, and taxes are not included; the excluded years affect the average.",
        ),
        (
            "The two stocks are only weakly correlated",
            f"The daily return correlation is {fnum(return_corr, 3)}. Correlation between close "
            f"levels is {fnum(df.pivot(index='Date', columns='Symbol', values='Close').corr().loc['ASIANPAINT', 'RELIANCE'], 3)}.",
            "The companies often respond to different industry and stock-specific drivers.",
            "2000-2021",
            "A two-stock portfolio could have benefited from diversification, but this is not a portfolio construction recommendation.",
            "High for the measured period",
            "Correlation can change over time; unadjusted corporate actions may affect the estimate.",
        ),
        (
            "Volume is linked to activity, not strongly to returns",
            f"Volume-Trades correlation is {fnum(ap_rel['volume_trades'], 3)} for ASIANPAINT and "
            f"{fnum(rel_rel['volume_trades'], 3)} for RELIANCE. Volume-Daily Return correlation is only "
            f"{fnum(ap_rel['return_volume_pearson'], 3)} and {fnum(rel_rel['return_volume_pearson'], 3)}, "
            f"while Volume-Absolute Return is {fnum(ap_rel['abs_return_volume'], 3)} and "
            f"{fnum(rel_rel['abs_return_volume'], 3)}.",
            "High-volume days are somewhat more likely to be large-move days, especially for RELIANCE, but volume does not predict direction.",
            "Available Trades/Delivery period; full return period",
            "Treat volume as a liquidity and activity indicator, not a directional signal.",
            "Moderate",
            "Trades and delivery fields have large historical gaps; correlation is not causation.",
        ),
        (
            "Trading activity changed structurally",
            f"ASIANPAINT's average volume rose from {fnum(ap_start_volume, 0)} in 2000-2004 "
            f"to {fnum(ap_end_volume, 0)} in 2020-2021. RELIANCE rose from "
            f"{fnum(rel_start_volume, 0)} to {fnum(rel_end_volume, 0)}. "
            f"The volume distribution is heavy-tailed: CV is {fnum(ap['volume_cv'], 2)} for ASIANPAINT and "
            f"{fnum(rel['volume_cv'], 2)} for RELIANCE.",
            "Liquidity and market participation increased substantially over the period, with very large spike days.",
            "2000-2021",
            "Monitor structural changes in volume separately from price performance.",
            "High on the counts; moderate on cause",
            "Splits, index inclusion, and market-wide changes are plausible but not verified in this file.",
        ),
        (
            "Volatility is regime-dependent",
            f"The break-masked 50-day volatility peaks at {fpct(trend['ASIANPAINT']['rolling'][50]['peak'])} "
            f"for ASIANPAINT and {fpct(trend['RELIANCE']['rolling'][50]['peak'])} for RELIANCE. "
            f"RELIANCE's peak occurs in the 2008-2009 crisis; ASIANPAINT's occurs in 2003, with a second "
            f"stress period in 2020.",
            "Risk is not constant: crisis periods produce much higher volatility than calm periods.",
            "2003, 2008-2009, 2020",
            "Use rolling volatility and drawdown monitoring; do not assume a single historical volatility applies at all times.",
            "Moderate to high",
            "The chart masks four structural returns; genuine volatility may still be understated around those dates.",
        ),
    ]

    for number, (title, evidence, interpretation, period, significance, confidence, limitation) in enumerate(insights, start=1):
        add(f"### Insight {number}: {title}")
        add("")
        add(f"- **Finding and numerical evidence:** {evidence}")
        add(f"- **Relevant period:** {period}")
        add(f"- **Interpretation:** {interpretation}")
        add(f"- **Business/financial significance:** {significance}")
        add(f"- **Confidence:** {confidence}")
        add(f"- **Data limitation:** {limitation}")
        add("")

    # 13. Recommendations
    add("## 13. Actionable Recommendations")
    add("")
    recommendation_rows = [
        ["Corporate actions", "Raw prices contain four declines below -35%, making cumulative returns and drawdowns unreliable.", "Obtain verified split/bonus adjustment factors and rebuild returns, volatility, and drawdowns on adjusted prices.", "Exchange corporate-action history and adjustment factors."],
        ["Turnover anomaly", f"Turnover is about {audit['turnover_ratio']:,.0f}x Volume x VWAP.", "Exclude Turnover from liquidity and traded-value comparisons until units are confirmed.", "Source-data documentation and reconciliation."],
        ["Missing activity data", f"{audit['missing']['Trades']:,} Trades and {audit['missing']['Deliverable Volume']:,} Deliverable Volume values are missing.", "Report activity metrics only for their valid periods; do not zero-fill; improve historical data capture.", "Exchange archives or vendor backfill."],
        ["Delivery inconsistencies", f"{audit['deliverable_gt']} records have deliverable volume above volume and {audit['pct_mismatch']} have percentage mismatches.", "Validate delivery fields against an independent source before using them for liquidity or ownership analysis.", "Trade-level and depository data."],
        ["Volatility monitoring", "Volatility clusters around 2003, 2008-2009, and 2020.", "Use rolling volatility and drawdown dashboards; flag regime changes rather than relying on full-period averages.", "Higher-frequency data and market-index context."],
        ["Comparison practice", "Nominal price and raw cumulative price change are misleading.", "Use percentage returns, break-excluded volatility, and segmented drawdowns for company comparison.", "Adjusted price series and risk-free rate."],
        ["Partial-year handling", "2021 contains only 80 records per company.", "Exclude 2021 from full-year averages and label it clearly in any chart or table.", "Complete 2021 data if a later extract becomes available."],
        ["Anomalous record", f"{len(audit['last_anomaly'])} Last price lies outside the daily high-low range.", "Keep the record but use Close for return calculations; investigate if Last is required for a specific use case.", "Exchange tick or trade data for 2000-10-13."],
    ]
    add(md_table(
        ["Area", "What the evidence shows", "Suggested action", "Additional information needed"],
        recommendation_rows,
        ["---", "---", "---", "---"],
    ))
    add("")
    add(
        "These are data-quality and analytical actions only. They are **not** buy, sell, "
        "or hold recommendations. Historical performance does not predict future returns."
    )
    add("")
    add("### Evidence classification")
    add("")
    add("- **Data-driven findings:** row counts, averages, quartiles, correlations, volatility, drawdowns, and volume totals reported above.")
    add("- **Analytical interpretations:** RELIANCE is more volatile on a break-excluded basis; ASIANPAINT shows stronger typical annual price returns; the volume gap narrowed.")
    add("- **Suggested actions:** corporate-action adjustment, turnover reconciliation, missing-data improvement, and risk monitoring.")
    add("- **Unverified explanations:** the exact causes of the four structural declines, the Turnover unit, and whether smaller corporate actions remain in the series.")
    add("")

    # 14. Limitations
    add("## 14. Data Limitations")
    add("")
    add("- **Unadjusted corporate actions are the largest limitation.** Raw returns, cumulative returns, annual returns, moving averages, volatility, and drawdowns are distorted around the four identified breaks.")
    add("- **No dividends or total-return data.** All performance figures are price-only.")
    add("- **No verified adjustment factors.** The segmented analysis is a sensitivity check, not a substitute for adjusted prices.")
    add("- **Missing activity fields.** Trades are unavailable before mid-2011; Deliverable Volume and %Deliverble are fully missing for 2000-2001 and have isolated gaps later.")
    add("- **Delivery inconsistencies.** Six records have Deliverable Volume above Volume, and seventeen have percentage inconsistencies.")
    add("- **Turnover scaling anomaly.** Turnover cannot be used for absolute traded-value comparisons.")
    add("- **One anomalous Last price.** It does not affect the Close-based analysis but prevents unrestricted use of Last.")
    add("- **Partial 2021.** The final year ends on 2021-04-30.")
    add("- **Two-company sample.** Results describe these two stocks only; they are not a market-wide study.")
    add("- **Survivorship and selection bias.** Both companies are well-known large caps that survived the period.")
    add("- **No risk-free rate, taxes, transaction costs, or inflation adjustment.** No Sharpe ratio or real-return conclusion is possible.")
    add("- **Correlation is not causation.** Volume, price, and volatility relationships are descriptive.")
    add("- **The -35% break threshold is heuristic.** It identifies likely structural events but does not prove a corporate action.")
    add("")

    # 15. Conclusion
    add("## 15. Final Conclusion")
    add("")
    add(
        "The project confirms that the dataset is structurally clean: 10,612 records, "
        "5,306 per company, no duplicates, no invalid dates, complete OHLCV fields, "
        "and no core OHLC violations. Cleaning preserved every valid record and left "
        "genuine historical gaps visible."
    )
    add("")
    add(
        "The advanced analysis shows two different historical profiles. RELIANCE was "
        "the more heavily traded stock and the more volatile stock after likely "
        "corporate-action breaks were isolated; it also suffered the deeper genuine "
        "drawdown in 2008. ASIANPAINT had the higher nominal average price and, "
        "on a break-excluded price-only basis, the stronger typical annual return and "
        "lower volatility. The two return series were only weakly correlated."
    )
    add("")
    add(
        "Those conclusions are **conditional**, not definitive. The source prices are "
        "unadjusted, dividends are absent, and several activity fields have major "
        "historical gaps. The correct next step is to obtain verified corporate-action "
        "adjustment factors and better activity data, then repeat the return, volatility, "
        "and drawdown analysis. Until then, the project supports data quality assessment, "
        "descriptive comparison, liquidity analysis, and risk-awareness - not an "
        "investment recommendation or a claim that historical performance will continue."
    )
    add("")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Main workflow
# ---------------------------------------------------------------------------
def main() -> None:
    df, audit = load_and_clean()
    df = add_derived_metrics(df)

    section("STEP 2: STATISTICAL, FINANCIAL, AND RISK ANALYSIS")
    annual = annual_returns_wide(df)
    monthly = monthly_returns_long(df)
    stats, breaks, segments = company_statistics(df, annual, monthly)
    correlations, return_corr, relationships = correlation_analysis(df)
    time_data = time_based_analysis(df)
    trend = rolling_and_trend_analysis(df)

    metrics = {
        "annual": annual,
        "monthly": monthly,
        "stats": stats,
        "breaks": breaks,
        "segments": segments,
        "correlations": correlations,
        "return_corr": return_corr,
        "relationships": relationships,
        "time_data": time_data,
        "trend": trend,
    }

    print(f"Annual return rows: {len(annual)}")
    print(f"Break events: {len(breaks)}")
    print(f"Cross-company daily return correlation: {return_corr:.4f}")
    print("Company summary:")
    for symbol in COMPANIES:
        item = stats[symbol]
        print(
            f"  {symbol}: avg close {item['close_mean']:.2f}, "
            f"avg volume {item['volume_mean']:,.0f}, "
            f"raw volatility {item['annualized_vol_raw']:.2%}, "
            f"break-excluded volatility {item['annualized_vol_exbreak']:.2%}, "
            f"raw max drawdown {item['drawdown']['max_drawdown']:.2%}"
        )

    generate_charts(df, annual, breaks, correlations, trend)

    section("STEP 4: BUILD FINAL REPORT")
    report = build_report(df, audit, metrics)
    REPORT_FILE.write_text(report, encoding="utf-8")
    print(f"Report saved: {REPORT_FILE.name}")

    # Final verification.
    section("FINAL VERIFICATION")
    assert REPORT_FILE.exists() and REPORT_FILE.stat().st_size > 0
    assert "## 15. Final Conclusion" in report
    assert report.count("### Insight ") == 10
    assert len(df) == audit["original_rows"] == 10612
    assert set(df["Symbol"].unique()) == {"ASIANPAINT", "RELIANCE"}
    assert sha256(INPUT_FILE.read_bytes()).hexdigest() == audit["original_hash"]
    chart_files = sorted(CHART_DIR.glob("*.png"))
    assert len(chart_files) >= 8
    print(f"Rows: {len(df):,} | Analysis columns: {df.shape[1]} "
          f"(cleaned CSV columns: {audit['final_cols']})")
    print(f"Companies: {sorted(df['Symbol'].unique())}")
    print(f"Charts present: {len(chart_files)}")
    print(f"Report size: {REPORT_FILE.stat().st_size:,} bytes")
    print("Original CSV unchanged: PASS")
    print("All checks passed.")


if __name__ == "__main__":
    main()
