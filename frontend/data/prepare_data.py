"""
Build the browser data layer for the stock analytics dashboard.

Source of truth : ../cleaned_stock_market_data.csv  (never modified)
Output          : ./stock_data.json                 (static, browser-readable)

The calculations deliberately mirror run_analysis.py so every dashboard KPI
matches the validated report:
  * close-to-close daily returns
  * 20/50/200-day moving averages
  * 20/50-day rolling annualized volatility (252 trading days)
  * raw drawdown and drawdown within corporate-action segments
  * extreme-break flag: daily return < -35% (heuristic, not verified data)
  * annual and monthly price returns
  * Pearson/Spearman correlation statistics

Run from the project root:
    python frontend/data/prepare_data.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[2]
CLEANED_FILE = BASE_DIR / "cleaned_stock_market_data.csv"
OUTPUT_FILE = Path(__file__).resolve().parent / "stock_data.json"

TRADING_DAYS = 252
BREAK_THRESHOLD = -0.35
COMPANY_ORDER = ["RELIANCE", "ASIANPAINT"]
COLORS = {"RELIANCE": "#38bdf8", "ASIANPAINT": "#f59e0b"}
CORR_VARS = [
    "Open", "High", "Low", "Close", "Volume", "Trades",
    "Deliverable Volume", "%Deliverble", "Daily_Return",
]
CORR_LABELS = {
    "Open": "Open",
    "High": "High",
    "Low": "Low",
    "Close": "Close",
    "Volume": "Volume",
    "Trades": "Trades",
    "Deliverable Volume": "Deliv. Vol",
    "%Deliverble": "%Deliv.",
    "Daily_Return": "Daily Ret",
}


def number(value, digits: int = 6):
    """JSON-safe rounded number."""
    if value is None:
        return None
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating, float)):
        return round(float(value), digits)
    return value


def iso(value):
    if value is None:
        return None
    if pd.isna(value):
        return None
    return pd.Timestamp(value).date().isoformat()


def build_derived(df: pd.DataFrame) -> pd.DataFrame:
    df = df.sort_values(["Symbol", "Date"]).reset_index(drop=True).copy()
    df["Daily_Return"] = df.groupby("Symbol")["Close"].pct_change()
    df["Year"] = df["Date"].dt.year
    df["Month"] = df["Date"].dt.to_period("M").astype(str)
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
    df["Volume90"] = df.groupby("Symbol")["Volume"].transform(
        lambda series: series.rolling(90, min_periods=30).mean()
    )
    df["Raw_Drawdown"] = df.groupby("Symbol")["Close"].transform(
        lambda series: series / series.cummax() - 1
    )
    df["Segment"] = df.groupby("Symbol")["Extreme_Break"].cumsum().astype(int)
    df["Seg_Drawdown"] = df.groupby(["Symbol", "Segment"])["Close"].transform(
        lambda series: series / series.cummax() - 1
    )
    return df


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
        "peak_date": iso(peak_date),
        "peak_close": float(peak_value),
        "trough_date": iso(group.iloc[trough_position]["Date"]),
        "trough_close": float(group.iloc[trough_position]["Close"]),
        "recovery_date": iso(recovery_date),
        "recovery_days": recovery_days,
    }


def segment_drawdowns(group: pd.DataFrame) -> list[dict]:
    group = group.sort_values("Date").reset_index(drop=True)
    break_positions = np.where(
        group["Daily_Return"].to_numpy() < BREAK_THRESHOLD
    )[0].tolist()
    segments = []
    start = 0
    for break_position in break_positions:
        segments.append(group.iloc[start:break_position])
        start = break_position
    segments.append(group.iloc[start:])

    rows = []
    for number, segment in enumerate(segments, start=1):
        if len(segment) < 2:
            continue
        detail = drawdown_details(segment)
        detail.update({
            "segment": number,
            "start": iso(segment["Date"].iloc[0]),
            "end": iso(segment["Date"].iloc[-1]),
            "rows": int(len(segment)),
        })
        rows.append(detail)
    return rows


def histogram(values: pd.Series, low: float = -0.10, high: float = 0.10,
              step: float = 0.005) -> dict:
    clean = values.dropna().astype(float)
    edges = np.round(np.arange(low, high + step / 2, step), 6)
    inside = clean[(clean >= low) & (clean <= high)]
    counts, _ = np.histogram(inside, bins=edges)
    return {
        "low": low,
        "high": high,
        "step": step,
        "edges": [number(edge, 6) for edge in edges],
        "counts": [int(count) for count in counts],
        "inside": int(len(inside)),
        "below": int((clean < low).sum()),
        "above": int((clean > high).sum()),
    }


def main() -> None:
    if not CLEANED_FILE.exists():
        raise SystemExit(f"Missing source file: {CLEANED_FILE}")

    raw = pd.read_csv(CLEANED_FILE, parse_dates=["Date"])
    raw["Year"] = raw["Date"].dt.year
    raw["Month"] = raw["Date"].dt.to_period("M").astype(str)
    df = build_derived(raw)

    dates = sorted(df["Date"].unique())
    date_index = pd.Index(dates)
    meta = {
        "title": "Reliance vs Asian Paints — Historical Market Analytics",
        "startDate": iso(dates[0]),
        "endDate": iso(dates[-1]),
        "periodLabel": "Jan 2000 – Apr 2021",
        "records": int(len(df)),
        "recordsPerCompany": int(len(df) / 2),
        "companies": COMPANY_ORDER,
        "dailyReturnObservations": int(df["Daily_Return"].notna().sum()),
        "columns": 15,
        "tradingDays": TRADING_DAYS,
        "breakThreshold": BREAK_THRESHOLD,
        "sourceFile": "cleaned_stock_market_data.csv",
        "originalFile": "RELIANCE_plus_ASIANPAINT_historical_data.csv",
        "generatedBy": "frontend/data/prepare_data.py",
        "dataQuality": {
            "duplicateRows": 0,
            "invalidDates": 0,
            "zeroOrNegativePrices": 0,
            "coreOhlcViolations": 0,
            "missingTrades": 5700,
            "missingDeliverable": 1023,
            "deliverableAboveVolume": 6,
            "deliverablePctMismatches": 17,
            "anomalousLastPrices": 1,
            "suspectedBreaks": 4,
            "partialYear": "2021 (Jan–Apr, 80 records per company)",
        },
        "colors": COLORS,
    }

    # Shared date axis -------------------------------------------------------
    dates_out = [pd.Timestamp(date).date().isoformat() for date in dates]
    series = {"dates": dates_out}

    companies = {}
    breaks_out = []
    segments_out = []
    raw_matrices = {}

    for symbol in COMPANY_ORDER:
        break_mask_group = df[df["Symbol"] == symbol].sort_values("Date").reset_index(drop=True)
        group = break_mask_group.set_index("Date").reindex(date_index).reset_index()
        group["Symbol"] = symbol

        returns = break_mask_group["Daily_Return"].dropna()
        ex_break = returns[returns >= BREAK_THRESHOLD]
        annual_series = (
            break_mask_group.groupby("Year")["Close"].agg(["first", "last"])
            .assign(Annual_Return=lambda frame: frame["last"] / frame["first"] - 1)["Annual_Return"]
        )
        full_annual = annual_series.loc[annual_series.index <= 2020]
        break_years = set(
            break_mask_group.loc[break_mask_group["Extreme_Break"], "Date"].dt.year.tolist()
        )
        comparable = annual_series.loc[
            (annual_series.index >= 2001)
            & (annual_series.index <= 2020)
            & (~annual_series.index.isin(break_years))
        ]
        monthly_series = (
            break_mask_group.groupby("Month")["Close"].agg(["first", "last"])
            .assign(Monthly_Return=lambda frame: frame["last"] / frame["first"] - 1)["Monthly_Return"]
        )
        monthly_series.index = pd.PeriodIndex(monthly_series.index, freq="M")

        last = break_mask_group.iloc[-1]
        raw_dd = drawdown_details(break_mask_group)
        segment_rows = segment_drawdowns(break_mask_group)
        segments_out.extend({"symbol": symbol, **row} for row in segment_rows)
        for row in segment_rows:
            row["symbol"] = symbol

        # Break events, defined once per company.
        previous_close = break_mask_group["Close"].shift(1)
        for position in break_mask_group.index[break_mask_group["Extreme_Break"]]:
            breaks_out.append({
                "symbol": symbol,
                "date": iso(break_mask_group.loc[position, "Date"]),
                "previousClose": number(previous_close.loc[position], 2),
                "close": number(break_mask_group.loc[position, "Close"], 2),
                "ratio": number(break_mask_group.loc[position, "Close"] / previous_close.loc[position], 6),
                "return": number(break_mask_group.loc[position, "Daily_Return"], 6),
            })

        # Arrays aligned to the shared date axis.
        arrays = {
            "close": [number(v, 2) for v in group["Close"]],
            "open": [number(v, 2) for v in group["Open"]],
            "high": [number(v, 2) for v in group["High"]],
            "low": [number(v, 2) for v in group["Low"]],
            "volume": [number(v, 0) for v in group["Volume"]],
            "volume90": [number(v, 0) if not pd.isna(v) else None for v in group["Volume90"]],
            "ma20": [number(v, 2) for v in group["MA20"]],
            "ma50": [number(v, 2) for v in group["MA50"]],
            "ma200": [number(v, 2) for v in group["MA200"]],
            "vol20": [number(v, 6) for v in group["Vol20"]],
            "vol50": [number(v, 6) for v in group["Vol50"]],
            "vol20Raw": [number(v, 6) for v in group["Vol20_Raw"]],
            "vol50Raw": [number(v, 6) for v in group["Vol50_Raw"]],
            "rawDrawdown": [number(v, 6) for v in group["Raw_Drawdown"]],
            "segDrawdown": [number(v, 6) for v in group["Seg_Drawdown"]],
            "dailyReturn": [number(v, 6) for v in group["Daily_Return"]],
            "segment": [int(v) + 1 for v in group["Segment"]],
            "isBreak": [bool(v) for v in group["Extreme_Break"]],
        }
        series[symbol] = arrays

        # Histograms use the actual returns, not the reindexed series.
        raw_hist = histogram(returns)
        ex_hist = histogram(ex_break)

        # Correlation matrix for this company.
        matrix = break_mask_group[CORR_VARS].corr()
        raw_matrices[symbol] = {
            "labels": [CORR_LABELS[column] for column in CORR_VARS],
            "columns": CORR_VARS,
            "matrix": [
                [number(matrix.loc[row, column], 4) for column in CORR_VARS]
                for row in CORR_VARS
            ],
        }

        # Annual series for the chart (2000-2021).
        annual_rows = []
        for year in range(2000, 2022):
            value = annual_series.get(year)
            annual_rows.append({
                "year": year,
                "value": number(value, 6) if value is not None and not pd.isna(value) else None,
                "partial": year == 2021,
            })

        # Monthly rows for the heatmap.
        monthly_rows = []
        for month, value in monthly_series.items():
            monthly_rows.append({
                "month": str(month),
                "year": int(month.year),
                "monthNumber": int(month.month),
                "value": number(value, 6),
            })

        # Latest moving-average positioning.
        latest = {
            "date": iso(last["Date"]),
            "close": number(last["Close"], 2),
            "ma20": number(last["MA20"], 2),
            "ma50": number(last["MA50"], 2),
            "ma200": number(last["MA200"], 2),
            "vol20": number(last["Vol20"], 6),
            "vol50": number(last["Vol50"], 6),
        }

        companies[symbol] = {
            "symbol": symbol,
            "name": "Reliance Industries" if symbol == "RELIANCE" else "Asian Paints",
            "color": COLORS[symbol],
            "records": int((raw["Symbol"] == symbol).sum()),
            "firstDate": iso(raw[raw["Symbol"] == symbol]["Date"].min()),
            "lastDate": iso(raw[raw["Symbol"] == symbol]["Date"].max()),
            "latest": latest,
            "metrics": {
                "closeMean": number(raw[raw["Symbol"] == symbol]["Close"].mean(), 2),
                "closeMedian": number(raw[raw["Symbol"] == symbol]["Close"].median(), 2),
                "closeStd": number(raw[raw["Symbol"] == symbol]["Close"].std(), 2),
                "closeMin": number(raw[raw["Symbol"] == symbol]["Close"].min(), 2),
                "closeMax": number(raw[raw["Symbol"] == symbol]["Close"].max(), 2),
                "volumeMean": number(raw[raw["Symbol"] == symbol]["Volume"].mean(), 0),
                "volumeMedian": number(raw[raw["Symbol"] == symbol]["Volume"].median(), 0),
                "volumeCv": number(raw[raw["Symbol"] == symbol]["Volume"].std() / raw[raw["Symbol"] == symbol]["Volume"].mean(), 4),
                "volumeMin": number(raw[raw["Symbol"] == symbol]["Volume"].min(), 0),
                "volumeMax": number(raw[raw["Symbol"] == symbol]["Volume"].max(), 0),
                "tradesMean": number(raw[raw["Symbol"] == symbol]["Trades"].mean(), 0),
                "deliverableMean": number(raw[raw["Symbol"] == symbol]["Deliverable Volume"].mean(), 0),
                "returnCount": int(len(returns)),
                "returnMean": number(returns.mean(), 6),
                "returnMedian": number(returns.median(), 6),
                "returnStd": number(returns.std(), 6),
                "returnMin": number(returns.min(), 6),
                "returnMax": number(returns.max(), 6),
                "returnSkew": number(returns.skew(), 4),
                "returnKurt": number(returns.kurt(), 4),
                "positiveDays": int((returns > 0).sum()),
                "negativeDays": int((returns < 0).sum()),
                "exBreakMean": number(ex_break.mean(), 6),
                "exBreakMedian": number(ex_break.median(), 6),
                "exBreakStd": number(ex_break.std(), 6),
                "exBreakMin": number(ex_break.min(), 6),
                "exBreakMax": number(ex_break.max(), 6),
                "exBreakSkew": number(ex_break.skew(), 4),
                "exBreakKurt": number(ex_break.kurt(), 4),
                "annualizedVolRaw": number(returns.std() * np.sqrt(TRADING_DAYS)),
                "annualizedVolExBreak": number(ex_break.std() * np.sqrt(TRADING_DAYS)),
                "outliers3sd": int(((returns - returns.mean()).abs() > 3 * returns.std()).sum()),
                "outlierShare": number(((returns - returns.mean()).abs() > 3 * returns.std()).mean(), 6),
                "monthlyCount": int(len(monthly_series)),
                "monthlyMean": number(monthly_series.mean(), 6),
                "monthlyMedian": number(monthly_series.median(), 6),
                "monthlyStd": number(monthly_series.std(), 6),
                "positiveMonths": int((monthly_series > 0).sum()),
                "negativeMonths": int((monthly_series < 0).sum()),
                "bestMonth": str(monthly_series.idxmax()),
                "bestMonthReturn": number(monthly_series.max(), 6),
                "worstMonth": str(monthly_series.idxmin()),
                "worstMonthReturn": number(monthly_series.min(), 6),
                "annualCountFull": int(len(full_annual)),
                "annualPositive": int((full_annual > 0).sum()),
                "annualNegative": int((full_annual < 0).sum()),
                "annualMean": number(full_annual.mean(), 6),
                "annualMedian": number(full_annual.median(), 6),
                "annualStd": number(full_annual.std(), 6),
                "bestYear": int(full_annual.idxmax()),
                "bestYearReturn": number(full_annual.max(), 6),
                "worstYear": int(full_annual.idxmin()),
                "worstYearReturn": number(full_annual.min(), 6),
                "annual2021": number(annual_series.get(2021), 6),
                "breakYears": sorted(int(year) for year in break_years),
                "comparableAnnualCount": int(len(comparable)),
                "comparableAnnualMean": number(comparable.mean(), 6),
                "comparableAnnualMedian": number(comparable.median(), 6),
                "comparableAnnualStd": number(comparable.std(), 6),
                "comparableAnnualMin": number(comparable.min(), 6),
                "comparableAnnualMax": number(comparable.max(), 6),
                "rawCumulativeReturn": number(last["Close"] / break_mask_group["Close"].iloc[0] - 1, 6),
                "rawPriceMultiple": number(last["Close"] / break_mask_group["Close"].iloc[0], 4),
                "firstClose": number(break_mask_group["Close"].iloc[0], 2),
                "lastClose": number(last["Close"], 2),
                "rawMaxDrawdown": number(raw_dd["max_drawdown"], 6),
                "rawDrawdownPeakDate": raw_dd["peak_date"],
                "rawDrawdownTroughDate": raw_dd["trough_date"],
                "rawDrawdownRecoveryDate": raw_dd["recovery_date"],
                "rawDrawdownRecoveryDays": raw_dd["recovery_days"],
                "deepestSegmentedDrawdown": number(min(row["max_drawdown"] for row in segment_rows), 6),
                "aboveMa200Share": number((break_mask_group["Close"] > break_mask_group["MA200"]).mean(), 6),
                "aboveMa50Share": number((break_mask_group["Close"] > break_mask_group["MA50"]).mean(), 6),
                "ma50AboveMa200Share": number((break_mask_group["MA50"] > break_mask_group["MA200"]).mean(), 6),
                "latestVol20": latest["vol20"],
                "latestVol50": latest["vol50"],
                "peakVol20": number(break_mask_group["Vol20"].max(), 6),
                "peakVol20Date": iso(break_mask_group.loc[break_mask_group["Vol20"].idxmax(), "Date"]),
                "peakVol50": number(break_mask_group["Vol50"].max(), 6),
                "peakVol50Date": iso(break_mask_group.loc[break_mask_group["Vol50"].idxmax(), "Date"]),
                "latestClose": latest["close"],
                "latestMa20": latest["ma20"],
                "latestMa50": latest["ma50"],
                "latestMa200": latest["ma200"],
            },
            "annual": annual_rows,
            "monthly": monthly_rows,
            "histogram": {"raw": raw_hist, "exBreak": ex_hist},
            "segments": segment_rows,
        }

    # Cross-company correlation ---------------------------------------------
    return_pivot = df.pivot(index="Date", columns="Symbol", values="Daily_Return")
    close_pivot = df.pivot(index="Date", columns="Symbol", values="Close")
    correlation = {
        "dailyReturn": number(return_pivot.corr().loc["ASIANPAINT", "RELIANCE"]),
        "closeLevel": number(close_pivot.corr().loc["ASIANPAINT", "RELIANCE"]),
        "heatmaps": raw_matrices,
        "relationships": {},
        "scatter": {
            "xSymbol": "ASIANPAINT",
            "ySymbol": "RELIANCE",
            "points": [],
            "outside": 0,
        },
    }

    # Scatter points: pair returns by date, clip the display window at ±10%.
    paired = return_pivot.dropna()
    for date, row in paired.iterrows():
        if abs(row["ASIANPAINT"]) > 0.10 or abs(row["RELIANCE"]) > 0.10:
            correlation["scatter"]["outside"] += 1
            continue
        correlation["scatter"]["points"].append([
            number(row["ASIANPAINT"], 6),
            number(row["RELIANCE"], 6),
        ])

    for symbol in COMPANY_ORDER:
        group = df[df["Symbol"] == symbol].dropna(subset=["Daily_Return"])
        correlation["relationships"][symbol] = {
            "openClose": number(group["Open"].corr(group["Close"]), 4),
            "highLow": number(group["High"].corr(group["Low"]), 4),
            "volumeTrades": number(group["Volume"].corr(group["Trades"]), 4),
            "volumeDeliverable": number(group["Volume"].corr(group["Deliverable Volume"]), 4),
            "returnVolumePearson": number(group["Daily_Return"].corr(group["Volume"]), 4),
            "returnVolumeSpearman": number(group["Daily_Return"].corr(group["Volume"], method="spearman"), 4),
            "absReturnVolume": number(group["Daily_Return"].abs().corr(group["Volume"]), 4),
            "closeVolume": number(group["Close"].corr(group["Volume"]), 4),
            "closeTrades": number(group["Close"].corr(group["Trades"]), 4),
            "pctDeliverableReturn": number(group["%Deliverble"].corr(group["Daily_Return"]), 4),
        }

    # Period volume summary --------------------------------------------------
    period_volume = {}
    for symbol in COMPANY_ORDER:
        group = df[df["Symbol"] == symbol]
        period_volume[symbol] = []
        for start, end in [(2000, 2004), (2005, 2009), (2010, 2014), (2015, 2019), (2020, 2021)]:
            value = group.loc[(group["Year"] >= start) & (group["Year"] <= end), "Volume"].mean()
            period_volume[symbol].append({
                "period": f"{start}–{end}",
                "averageVolume": number(value, 0),
            })

    # Calendar-month averages ------------------------------------------------
    month_of_year = {}
    for symbol in COMPANY_ORDER:
        group = df[df["Symbol"] == symbol].sort_values("Date")
        monthly = (
            group.groupby("Month")["Close"].agg(["first", "last"])
            .assign(Return=lambda frame: frame["last"] / frame["first"] - 1)
        )
        month_numbers = pd.PeriodIndex(monthly.index, freq="M").month
        averages = monthly.groupby(month_numbers)["Return"].mean()
        month_of_year[symbol] = [
            {"month": int(month), "averageReturn": number(averages.get(month), 6)}
            for month in range(1, 13)
        ]

    payload = {
        "meta": meta,
        "companies": companies,
        "series": series,
        "correlation": correlation,
        "breaks": sorted(breaks_out, key=lambda row: row["date"]),
        "segments": sorted(segments_out, key=lambda row: (row["symbol"], row["segment"])),
        "periodVolume": period_volume,
        "monthOfYear": month_of_year,
    }

    # Validate against the report before writing anything.
    checks = {
        ("RELIANCE", "closeMean"): 1011.32,
        ("RELIANCE", "volumeMean"): 5583028,
        ("RELIANCE", "annualizedVolExBreak"): 0.3477,
        ("RELIANCE", "deepestSegmentedDrawdown"): -0.6835,
        ("RELIANCE", "comparableAnnualMean"): 0.1927,
        ("RELIANCE", "aboveMa200Share"): 0.5952,
        ("ASIANPAINT", "closeMean"): 1247.41,
        ("ASIANPAINT", "volumeMean"): 509672,
        ("ASIANPAINT", "annualizedVolExBreak"): 0.2815,
        ("ASIANPAINT", "deepestSegmentedDrawdown"): -0.4494,
        ("ASIANPAINT", "comparableAnnualMean"): 0.3062,
        ("ASIANPAINT", "aboveMa200Share"): 0.7130,
    }
    for (symbol, key), expected in checks.items():
        actual = companies[symbol]["metrics"][key]
        if actual is None or abs(actual - expected) > (1 if key == "volumeMean" else 0.00011):
            raise SystemExit(f"Validation failed for {symbol}.{key}: {actual} != {expected}")

    if abs(correlation["dailyReturn"] - 0.1697) > 0.00011:
        raise SystemExit(f"Daily return correlation validation failed: {correlation['dailyReturn']}")
    if len(series["dates"]) != 5306 or len(payload["breaks"]) != 4:
        raise SystemExit("Row/break count validation failed")

    OUTPUT_FILE.write_text(
        json.dumps(payload, separators=(",", ":"), ensure_ascii=False, allow_nan=False),
        encoding="utf-8",
    )
    size_mb = OUTPUT_FILE.stat().st_size / (1024 * 1024)
    print(f"Wrote {OUTPUT_FILE} ({size_mb:.2f} MB)")
    print(f"Dates: {len(series['dates']):,} | Breaks: {len(payload['breaks'])}")
    print(f"Daily return correlation: {correlation['dailyReturn']:.4f}")
    for symbol in COMPANY_ORDER:
        m = companies[symbol]["metrics"]
        print(
            f"{symbol:10s} close={m['closeMean']:.2f} vol={m['volumeMean']:.0f} "
            f"volEx={m['annualizedVolExBreak']:.2%} segDD={m['deepestSegmentedDrawdown']:.2%} "
            f"annRet={m['comparableAnnualMean']:.2%} above200={m['aboveMa200Share']:.2%}"
        )


if __name__ == "__main__":
    main()
