/* ==========================================================================
   MarketLens — content renderers
   Tables, heatmaps, metrics, insights and recommendations.
   ========================================================================== */

(function () {
  "use strict";

  const ML = window.MarketLens;

  function companyBadge(symbol) {
    const cls = symbol === "RELIANCE" ? "rel" : "ap";
    return `<span class="company-dot ${cls}"></span>${ML.escapeHtml(symbol)}`;
  }

  function positionWord(close, average) {
    if (average === null || average === undefined) return "—";
    return close >= average ? "Above" : "Below";
  }

  function colorTextFor(background) {
    const rgb = String(background).match(/rgb\(([^)]+)\)/);
    if (!rgb) return ML.state.theme === "dark" ? "#f8fafc" : "#0b1524";
    const [r, g, b] = rgb[1].split(",").map(Number);
    const luminance = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255;
    return luminance > 0.58 ? "#0b1524" : "#f8fafc";
  }

  function returnColor(value) {
    const neutral = ML.cssVar("--surface-3");
    const t = ML.clamp(Number(value) / 0.20, -1, 1);
    const target = t >= 0 ? ML.cssVar("--pos") : ML.cssVar("--neg");
    const background = ML.mixColor(neutral, target, Math.pow(Math.abs(t), 0.65));
    return { background, color: colorTextFor(background) };
  }

  function correlationColor(value) {
    const neutral = ML.cssVar("--surface-3");
    const t = ML.clamp(Number(value), -1, 1);
    const target = t >= 0 ? ML.cssVar("--accent") : ML.cssVar("--neg");
    const background = ML.mixColor(neutral, target, Math.pow(Math.abs(t), 0.7));
    return { background, color: colorTextFor(background) };
  }

  /* ------------------------------- Overview ------------------------------- */
  function renderSnapshot() {
    const container = document.getElementById("snapshotTable");
    if (!container || !ML.state.data) return;
    const companies = ML.state.data.meta.companies;
    const rows = companies.map((symbol) => {
      const company = ML.state.data.companies[symbol];
      const latest = company.latest;
      const cells = [
        ["20D", latest.ma20],
        ["50D", latest.ma50],
        ["200D", latest.ma200],
      ].map(([label, average]) => {
        const word = positionWord(latest.close, average);
        const cls = word === "Above" ? "up" : "down";
        return `<span class="${cls}">${word}</span><span class="ma-value" title="${label} moving average">${ML.fmtCurrency(average)}</span>`;
      }).join("");
      return `
        <div class="snapshot-row">
          <span>${companyBadge(symbol)}</span>
          <span title="Latest close in the dataset">${ML.fmtCurrency(latest.close)}</span>
          ${cells}
        </div>
      `;
    }).join("");

    container.innerHTML = `
      <div class="snapshot-row head">
        <span>Company</span><span>Close</span><span>20D MA</span><span>50D MA</span><span>200D MA</span>
      </div>
      ${rows}
    `;
  }

  /* ----------------------------- Comparison ------------------------------- */
  function renderComparisonTable() {
    const body = document.getElementById("comparisonTableBody");
    if (!body || !ML.state.data) return;
    const ap = ML.state.data.companies.ASIANPAINT.metrics;
    const rel = ML.state.data.companies.RELIANCE.metrics;

    const rows = [
      {
        label: "Average close",
        ap: ap.closeMean,
        rel: rel.closeMean,
        format: (value) => ML.fmtCurrency(value),
      },
      {
        label: "Median close",
        ap: ap.closeMedian,
        rel: rel.closeMedian,
        format: (value) => ML.fmtCurrency(value),
      },
      {
        label: "Average daily volume",
        ap: ap.volumeMean,
        rel: rel.volumeMean,
        format: (value) => `<span title="${ML.fmtInt(value)} shares">${ML.fmtVolume(value)}</span>`,
      },
      {
        label: "Break-excluded annualized volatility",
        ap: ap.annualizedVolExBreak,
        rel: rel.annualizedVolExBreak,
        format: (value) => ML.fmtPct(value),
        note: "Lower volatility is a less risky historical profile.",
      },
      {
        label: "Deepest segmented drawdown",
        ap: ap.deepestSegmentedDrawdown,
        rel: rel.deepestSegmentedDrawdown,
        format: (value) => ML.fmtPct(value),
        note: "Lower means a deeper drawdown.",
      },
      {
        label: "Break-excluded average annual return",
        ap: ap.comparableAnnualMean,
        rel: rel.comparableAnnualMean,
        format: (value) => ML.fmtPct(value),
        note: "Price-only sensitivity view; not a total return.",
      },
      {
        label: "Positive full years",
        ap: ap.annualPositive,
        rel: rel.annualPositive,
        format: (value, metrics) => `${ML.fmtInt(value)} / ${ML.fmtInt(metrics.annualCountFull)}`,
      },
      {
        label: "Days above 200DMA",
        ap: ap.aboveMa200Share,
        rel: rel.aboveMa200Share,
        format: (value) => ML.fmtPct(value),
      },
    ];

    body.innerHTML = rows.map((row) => {
      const apHigher = row.ap > row.rel;
      const relHigher = row.rel > row.ap;
      const equal = row.ap === row.rel;
      const apBadge = equal ? "Equal" : apHigher ? "Higher" : "Lower";
      const relBadge = equal ? "Equal" : relHigher ? "Higher" : "Lower";
      const apClass = equal ? "neutral" : apHigher ? "higher" : "lower";
      const relClass = equal ? "neutral" : relHigher ? "higher" : "lower";
      const direction = equal
        ? "Tie"
        : `${apHigher ? "AP" : "REL"} higher`;
      const title = row.note ? ` title="${row.note}"` : "";
      return `
        <tr${title}>
          <td>${row.label}</td>
          <td class="num"><span class="cell-value">${row.format(row.ap, ap)}</span> <span class="dir-badge ${apClass}">${apBadge}</span></td>
          <td class="num"><span class="cell-value">${row.format(row.rel, rel)}</span> <span class="dir-badge ${relClass}">${relBadge}</span></td>
          <td><span class="dir-badge neutral">${direction}</span></td>
        </tr>
      `;
    }).join("");
  }

  /* --------------------------- Moving average note ------------------------ */
  function renderMaNote() {
    const note = document.getElementById("maNote");
    if (!note || !ML.state.data) return;
    const company = ML.resolveCompany(ML.state.maCompany);
    const latest = ML.state.data.companies[company].latest;
    const parts = [
      ["20D", latest.ma20],
      ["50D", latest.ma50],
      ["200D", latest.ma200],
    ].map(([label, average]) => {
      const word = latest.close >= average ? "above" : "below";
      return `${word} its ${label} MA (${ML.fmtCurrency(average)})`;
    });
    note.textContent = `${company} closed at ${ML.fmtCurrency(latest.close)} on ${ML.fmtDate(latest.date)} — ${parts.join(", ")}. Moving averages lag and jump around structural breaks; they are not trading signals.`;
  }

  /* ------------------------------ Returns -------------------------------- */
  function renderDistributionNote() {
    const note = document.getElementById("distributionNote");
    if (!note || !ML.state.data) return;
    const selected = ML.selectedCompanies();
    const pieces = selected.map((symbol) => {
      const hist = ML.state.data.companies[symbol].histogram.raw;
      return `${symbol}: ${hist.below} below and ${hist.above} above the window`;
    });
    note.textContent = `Axis clipped at ±10%. Outside the window — ${pieces.join("; ")}. The four structural declines are among these excluded tails; raw returns are strongly non-normal, and break-excluded returns are still fat-tailed.`;
  }

  function renderReturnStats() {
    const body = document.getElementById("returnStatsBody");
    if (!body || !ML.state.data) return;
    const ap = ML.state.data.companies.ASIANPAINT.metrics;
    const rel = ML.state.data.companies.RELIANCE.metrics;

    const rows = [
      ["Mean daily return", ap.returnMean, ap.exBreakMean, rel.returnMean, rel.exBreakMean, 3],
      ["Median daily return", ap.returnMedian, ap.exBreakMedian, rel.returnMedian, rel.exBreakMedian, 2],
      ["Standard deviation", ap.returnStd, ap.exBreakStd, rel.returnStd, rel.exBreakStd, 4],
      ["Minimum", ap.returnMin, ap.exBreakMin, rel.returnMin, rel.exBreakMin, 2],
      ["Maximum", ap.returnMax, ap.exBreakMax, rel.returnMax, rel.exBreakMax, 2],
      ["Skewness", ap.returnSkew, ap.exBreakSkew, rel.returnSkew, rel.exBreakSkew, 3],
      ["Excess kurtosis", ap.returnKurt, ap.exBreakKurt, rel.returnKurt, rel.exBreakKurt, 2],
      ["Annualized volatility", ap.annualizedVolRaw, ap.annualizedVolExBreak, rel.annualizedVolRaw, rel.annualizedVolExBreak, 2],
    ];

    body.innerHTML = rows.map(([label, apRaw, apEx, relRaw, relEx, digits], index) => {
      const isKurtosis = label === "Excess kurtosis";
      const fmt = (value) => isKurtosis ? ML.fmtNum(value, digits) : ML.fmtPct(value, digits);
      return `
        <tr>
          <td>${label}</td>
          <td class="num">${fmt(apRaw)}</td>
          <td class="num">${fmt(apEx)}</td>
          <td class="num">${fmt(relRaw)}</td>
          <td class="num">${fmt(relEx)}</td>
        </tr>
      `;
    }).join("") + `
      <tr>
        <td>3σ outliers (raw)</td>
        <td class="num">${ML.fmtInt(ap.outliers3sd)}</td>
        <td class="num">—</td>
        <td class="num">${ML.fmtInt(rel.outliers3sd)}</td>
        <td class="num">—</td>
      </tr>
    `;
  }

  function renderMonthlyHeatmap() {
    const container = document.getElementById("monthlyHeatmap");
    if (!container || !ML.state.data) return;
    const companySymbol = ML.resolveCompany(ML.state.monthlyCompany);
    const company = ML.state.data.companies[companySymbol];
    const values = new Map(company.monthly.map((row) => [row.month, row.value]));
    const monthLabels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

    let html = `<div class="hm-label head"></div>${monthLabels.map((month) => `<div class="hm-label head">${month}</div>`).join("")}`;
    for (let year = 2000; year <= 2021; year += 1) {
      html += `<div class="hm-label">${year}</div>`;
      for (let month = 1; month <= 12; month += 1) {
        const key = `${year}-${String(month).padStart(2, "0")}`;
        const value = values.get(key);
        if (value === null || value === undefined) {
          html += `<div class="hm-cell is-empty" title="${ML.fmtMonth(key)}: no data" aria-label="${ML.fmtMonth(key)}: no data">–</div>`;
          continue;
        }
        const palette = returnColor(value);
        const pct = value * 100;
        const text = Math.abs(pct) >= 0.5 ? `${pct > 0 ? "+" : ""}${Math.round(pct)}` : "";
        const title = `${ML.fmtMonth(key)}: ${ML.fmtSignedPct(value)}`;
        html += `<div class="hm-cell" style="background:${palette.background};color:${palette.color};text-shadow:${ML.state.theme === "dark" ? "0 1px 2px rgba(0,0,0,.35)" : "none"}" title="${title}" aria-label="${title}">${text}</div>`;
      }
    }
    container.innerHTML = html;

    const note = document.getElementById("monthlyNote");
    if (note) {
      note.textContent = `${companySymbol}: ${company.metrics.positiveMonths} positive and ${company.metrics.negativeMonths} negative months out of ${company.metrics.monthlyCount}; average ${ML.fmtPct(company.metrics.monthlyMean)}, median ${ML.fmtPct(company.metrics.monthlyMedian)}. Best ${ML.fmtMonth(company.metrics.bestMonth)} ${ML.fmtSignedPct(company.metrics.bestMonthReturn)}; worst ${ML.fmtMonth(company.metrics.worstMonth)} ${ML.fmtSignedPct(company.metrics.worstMonthReturn)}. The worst months coincide with suspected breaks and are not ordinary losses.`;
    }
  }

  /* -------------------------------- Risk --------------------------------- */
  function renderSegmentTable() {
    const body = document.getElementById("segmentTableBody");
    if (!body || !ML.state.data) return;
    const rows = ML.state.data.segments.map((segment) => {
      const recovery = segment.recovery_date ? ML.fmtDate(segment.recovery_date) : "Not observed";
      const days = segment.recovery_days === null || segment.recovery_days === undefined
        ? "—"
        : ML.fmtInt(segment.recovery_days);
      return `
        <tr>
          <td>${companyBadge(segment.symbol)}</td>
          <td class="num">S${segment.segment}</td>
          <td>${ML.fmtDate(segment.start)} – ${ML.fmtDate(segment.end)}</td>
          <td class="num">${ML.fmtPct(segment.max_drawdown)}</td>
          <td class="num">${ML.fmtDate(segment.peak_date)}<br><span class="table-sub">${ML.fmtCurrency(segment.peak_close)}</span></td>
          <td class="num">${ML.fmtDate(segment.trough_date)}<br><span class="table-sub">${ML.fmtCurrency(segment.trough_close)}</span></td>
          <td>${recovery}</td>
          <td class="num">${days}</td>
        </tr>
      `;
    }).join("");
    body.innerHTML = rows;
  }

  /* ----------------------------- Correlation ----------------------------- */
  function renderCorrelationHeatmaps() {
    const container = document.getElementById("correlationHeatmaps");
    if (!container || !ML.state.data) return;
    const selected = ML.selectedCompanies();
    const heatmaps = ML.state.data.correlation.heatmaps;
    container.innerHTML = selected.map((symbol) => {
      const data = heatmaps[symbol];
      const labels = data.labels;
      const matrix = data.matrix;
      let grid = `<div class="hm-label head"></div>${labels.map((label) => `<div class="hm-label head" title="${ML.escapeHtml(label)}">${ML.escapeHtml(label)}</div>`).join("")}`;
      matrix.forEach((row, rowIndex) => {
        grid += `<div class="hm-label" title="${ML.escapeHtml(data.columns[rowIndex])}">${ML.escapeHtml(labels[rowIndex])}</div>`;
        row.forEach((value, columnIndex) => {
          const palette = correlationColor(value);
          const numeric = Number(value);
          const shown = Math.abs(numeric) < 0.005 ? "0.00" : numeric.toFixed(2);
          const title = `${data.columns[rowIndex]} vs ${data.columns[columnIndex]}: ${numeric.toFixed(4)}`;
          grid += `<div class="hm-cell" style="background:${palette.background};color:${palette.color};text-shadow:${ML.state.theme === "dark" ? "0 1px 2px rgba(0,0,0,.35)" : "none"}" title="${title}" aria-label="${title}">${shown}</div>`;
        });
      });
      return `
        <div class="heatmap-panel">
          <h4>${companyBadge(symbol)}</h4>
          <div class="corr-heatmap" aria-label="${symbol} correlation heatmap">${grid}</div>
        </div>
      `;
    }).join("");
    container.style.gridTemplateColumns = selected.length === 1 ? "1fr" : "";
  }

  function renderRelationshipTable() {
    const body = document.getElementById("relationshipTableBody");
    if (!body || !ML.state.data) return;
    const ap = ML.state.data.correlation.relationships.ASIANPAINT;
    const rel = ML.state.data.correlation.relationships.RELIANCE;

    const rows = [
      ["Open vs Close", ap.openClose, rel.openClose, "Extremely strong same-day price link"],
      ["High vs Low", ap.highLow, rel.highLow, "Daily range fields move together"],
      ["Volume vs Trades", ap.volumeTrades, rel.volumeTrades, "Strong activity link; available period only"],
      ["Volume vs Deliverable Volume", ap.volumeDeliverable, rel.volumeDeliverable, "Strong delivery-activity link; available period only"],
      ["Volume vs Daily Return (Pearson)", ap.returnVolumePearson, rel.returnVolumePearson, "Weak linear relationship"],
      ["Volume vs Daily Return (Spearman)", ap.returnVolumeSpearman, rel.returnVolumeSpearman, "Weak rank relationship"],
      ["Volume vs Absolute Return", ap.absReturnVolume, rel.absReturnVolume, "Busier days have somewhat larger moves"],
      ["Close vs Volume", ap.closeVolume, rel.closeVolume, "Weak to modest; long-term trends affect the estimate"],
      ["Close vs Trades", ap.closeTrades, rel.closeTrades, "Activity link; not available for the full period"],
      ["% Deliverable vs Daily Return", ap.pctDeliverableReturn, rel.pctDeliverableReturn, "Very weak; delivery data has historical gaps"],
    ];

    body.innerHTML = rows.map(([label, apValue, relValue, reading]) => `
      <tr>
        <td>${label}</td>
        <td class="num">${ML.fmtNum(apValue, 4)}</td>
        <td class="num">${ML.fmtNum(relValue, 4)}</td>
        <td>${reading}</td>
      </tr>
    `).join("");
  }

  function renderCrossScatterNote() {
    const note = document.getElementById("crossScatterNote");
    if (!note || !ML.state.data) return;
    const scatter = ML.state.data.correlation.scatter;
    note.textContent = `${ML.fmtInt(scatter.points.length)} paired observations are inside the ±10% display window; ${ML.fmtInt(scatter.outside)} extreme days are outside. The cloud is wide and only weakly upward-sloping (r = ${Number(ML.state.data.correlation.dailyReturn).toFixed(4)}).`;
  }

  /* ------------------------------- Insights ------------------------------- */
  function confidenceClass(value) {
    return value.toLowerCase().includes("high") ? "confidence-high" : "confidence-moderate";
  }

  function renderInsights() {
    const grid = document.getElementById("insightGrid");
    if (!grid || !ML.state.data) return;
    const ap = ML.state.data.companies.ASIANPAINT.metrics;
    const rel = ML.state.data.companies.RELIANCE.metrics;
    const relApVolume = rel.volumeMean / ap.volumeMean;
    const apPeriod = ML.state.data.periodVolume.ASIANPAINT;
    const relPeriod = ML.state.data.periodVolume.RELIANCE;
    const earlyRatio = relPeriod[0].averageVolume / apPeriod[0].averageVolume;
    const lateRatio = relPeriod[4].averageVolume / apPeriod[4].averageVolume;
    const apRelationships = ML.state.data.correlation.relationships.ASIANPAINT;
    const relRelationships = ML.state.data.correlation.relationships.RELIANCE;

    const insights = [
      {
        title: "RELIANCE dominates trading activity, but the gap narrowed",
        category: "Liquidity",
        finding: `RELIANCE's average daily volume is roughly ${relApVolume.toFixed(1)}× ASIANPAINT's. The ratio fell from about ${earlyRatio.toFixed(1)}× in 2000–2004 to about ${lateRatio.toFixed(1)}× in 2020–2021.`,
        evidence: `Average daily volume: ${ML.fmtInt(rel.volumeMean)} shares for RELIANCE versus ${ML.fmtInt(ap.volumeMean)} for ASIANPAINT. ASIANPAINT's average rose from ${ML.fmtInt(apPeriod[0].averageVolume)} to ${ML.fmtInt(apPeriod[4].averageVolume)} across the period.`,
        implication: "Volume is the more defensible liquidity measure here. Share counts change after splits, and Turnover is distorted by a scaling anomaly, so do not compare traded value without adjustment.",
        period: "2000–2021",
        confidence: "High on volume counts; moderate on interpretation",
      },
      {
        title: "RELIANCE is more volatile after suspected breaks are isolated",
        category: "Risk",
        finding: `Break-excluded annualized volatility is ${ML.fmtPct(rel.annualizedVolExBreak)} for RELIANCE versus ${ML.fmtPct(ap.annualizedVolExBreak)} for ASIANPAINT. Raw volatility is ${ML.fmtPct(rel.annualizedVolRaw)} versus ${ML.fmtPct(ap.annualizedVolRaw)}.`,
        evidence: `The four suspected breaks are ASIANPAINT 2000-08-02 and 2013-07-30, and RELIANCE 2009-11-26 and 2017-09-07. The break-excluded measure masks those four returns only.`,
        implication: "Use break-excluded and rolling volatility for risk monitoring. Raw full-period volatility overstates risk for both companies and is dominated by structural price resets.",
        period: "2000–2021",
        confidence: "High for the sensitivity measure",
      },
      {
        title: "RELIANCE had the deeper genuine drawdown",
        category: "Drawdown",
        finding: `Raw maximum drawdowns are ${ML.fmtPct(ap.rawMaxDrawdown)} for ASIANPAINT and ${ML.fmtPct(rel.rawMaxDrawdown)} for RELIANCE. Within segments split at suspected breaks, the deepest drawdowns are ${ML.fmtPct(ap.deepestSegmentedDrawdown)} and ${ML.fmtPct(rel.deepestSegmentedDrawdown)}.`,
        evidence: `RELIANCE's deepest segmented decline ran from ${ML.fmtDate(ML.state.data.companies.RELIANCE.segments[0].peak_date)} to ${ML.fmtDate(ML.state.data.companies.RELIANCE.segments[0].trough_date)} during the 2008 crisis. ASIANPAINT's raw drawdown crosses its 2013 price reset.`,
        implication: "Raw drawdown must not be used as a risk ranking. Segment-aware drawdown is more informative, though segment boundaries are inferred from a heuristic rather than verified corporate actions.",
        period: "Raw: full period; segmented: 2008 crisis",
        confidence: "High on raw numbers; moderate on segmented interpretation",
      },
      {
        title: "ASIANPAINT shows stronger comparable annual price returns",
        category: "Returns",
        finding: `Excluding years containing suspected breaks, ASIANPAINT's average annual return is ${ML.fmtPct(ap.comparableAnnualMean)} versus ${ML.fmtPct(rel.comparableAnnualMean)} for RELIANCE. Positive full years are ${ap.annualPositive} of ${ap.annualCountFull} and ${rel.annualPositive} of ${rel.annualCountFull}.`,
        evidence: `The comparable window is 2001–2020. ASIANPAINT excludes 2013; RELIANCE excludes 2009 and 2017. Median comparable annual returns are ${ML.fmtPct(ap.comparableAnnualMedian)} and ${ML.fmtPct(rel.comparableAnnualMedian)}.`,
        implication: "Present this as a sensitivity result, not a total-return ranking. Dividends, taxes, other corporate actions and transaction costs are absent, and the excluded years materially affect the average.",
        period: "2001–2020, break years excluded",
        confidence: "Moderate",
      },
      {
        title: "The two stocks are only weakly correlated",
        category: "Correlation",
        finding: `Daily return correlation is ${Number(ML.state.data.correlation.dailyReturn).toFixed(4)}. Close-level correlation is ${Number(ML.state.data.correlation.closeLevel).toFixed(4)}.`,
        evidence: `The estimate uses ${ML.fmtInt(ML.state.data.correlation.scatter.points.length + ML.state.data.correlation.scatter.outside)} paired daily return observations. The relationship is positive but weak: the stocks often respond to different stock-specific and industry drivers.`,
        implication: "There was diversification potential in this two-stock sample, but correlation is unstable and can rise in stress periods. It is not a portfolio construction recommendation.",
        period: "2000–2021",
        confidence: "High for the measured period",
      },
      {
        title: "Volume alone does not explain return direction",
        category: "Liquidity & returns",
        finding: `Volume–daily-return correlation is ${Number(apRelationships.returnVolumePearson).toFixed(4)} for ASIANPAINT and ${Number(relRelationships.returnVolumePearson).toFixed(4)} for RELIANCE. Volume–absolute-return correlation is stronger at ${Number(apRelationships.absReturnVolume).toFixed(4)} and ${Number(relRelationships.absReturnVolume).toFixed(4)}.`,
        evidence: `Volume–Trades correlation is ${Number(apRelationships.volumeTrades).toFixed(4)} for ASIANPAINT and ${Number(relRelationships.volumeTrades).toFixed(4)} for RELIANCE. High-volume days are somewhat more likely to be large-move days, but direction is not predictable from volume.`,
        implication: "Treat volume as a liquidity and activity indicator, not a directional signal. Trades and delivery fields have major historical gaps, and correlation is not causation.",
        period: "Available activity period; full return period",
        confidence: "Moderate",
      },
      {
        title: "Volatility changes across market regimes",
        category: "Risk regimes",
        finding: `The break-masked 50-day volatility peak is ${ML.fmtPct(ap.peakVol50)} for ASIANPAINT (${ML.fmtDate(ap.peakVol50Date)}) and ${ML.fmtPct(rel.peakVol50)} for RELIANCE (${ML.fmtDate(rel.peakVol50Date)}). Latest 20-day volatility is ${ML.fmtPct(ap.latestVol20)} and ${ML.fmtPct(rel.latestVol20)}.`,
        evidence: `Crisis periods dominate: RELIANCE in 2008–2009 and ASIANPAINT in 2003 and 2020. A single full-period average hides these regime shifts.`,
        implication: "Monitor rolling 20- and 50-day volatility and flag regime changes rather than relying on one historical volatility number. Do not assume a calm period will persist.",
        period: "2003, 2008–2009, 2020",
        confidence: "Moderate to high",
      },
    ];

    grid.innerHTML = insights.map((insight, index) => `
      <article class="insight-card">
        <div class="insight-card-top">
          <span class="insight-number">${String(index + 1).padStart(2, "0")}</span>
          <span class="insight-category">${insight.category}</span>
        </div>
        <h3>${insight.title}</h3>
        <div class="insight-block">
          <span>Finding</span>
          <p>${insight.finding}</p>
        </div>
        <div class="insight-block insight-evidence">
          <span>Numerical evidence</span>
          <p>${insight.evidence}</p>
        </div>
        <div class="insight-block">
          <span>Business implication</span>
          <p>${insight.implication}</p>
        </div>
        <div class="insight-meta">
          <span>${insight.period}</span>
          <span class="${confidenceClass(insight.confidence)}">${insight.confidence}</span>
        </div>
      </article>
    `).join("");
  }

  /* ---------------------------- Recommendations --------------------------- */
  function renderRecommendations() {
    const grid = document.getElementById("recommendationGrid");
    if (!grid || !ML.state.data) return;
    const ap = ML.state.data.companies.ASIANPAINT.metrics;
    const rel = ML.state.data.companies.RELIANCE.metrics;

    const recommendations = [
      {
        icon: "i-shield",
        title: "Risk Management",
        found: `Raw volatility is ${ML.fmtPct(ap.annualizedVolRaw)} for ASIANPAINT and ${ML.fmtPct(rel.annualizedVolRaw)} for RELIANCE, but break-excluded volatility is ${ML.fmtPct(ap.annualizedVolExBreak)} and ${ML.fmtPct(rel.annualizedVolExBreak)}.`,
        action: "Use break-excluded volatility alongside raw volatility, and review risk during 2003, 2008–2009 and 2020 stress periods.",
        why: "A single raw volatility number mixes genuine market risk with four unadjusted price resets. A dual view avoids overstating risk without hiding it.",
      },
      {
        icon: "i-nodes",
        title: "Portfolio Diversification",
        found: `Daily return correlation is ${Number(ML.state.data.correlation.dailyReturn).toFixed(4)} — weak positive — while close-level correlation is ${Number(ML.state.data.correlation.closeLevel).toFixed(4)}.`,
        action: "Treat the low correlation as a historical observation to test, not a stable input. Re-estimate it across sub-periods and stress windows.",
        why: "Correlation can rise when markets fall. A two-stock sample is too narrow for a portfolio decision, but the weak relationship is relevant context.",
      },
      {
        icon: "i-activity",
        title: "Trading Activity Monitoring",
        found: `RELIANCE averages ${ML.fmtVolume(rel.volumeMean)} shares per day versus ${ML.fmtVolume(ap.volumeMean)} for ASIANPAINT. The volume ratio narrowed from about ${(ML.state.data.periodVolume.RELIANCE[0].averageVolume / ML.state.data.periodVolume.ASIANPAINT[0].averageVolume).toFixed(1)}× to ${(ML.state.data.periodVolume.RELIANCE[4].averageVolume / ML.state.data.periodVolume.ASIANPAINT[4].averageVolume).toFixed(1)}×.`,
        action: "Track volume as a liquidity and participation indicator, and monitor structural shifts separately from price performance.",
        why: "Volume growth can reflect splits, index inclusion or market-wide changes. It does not establish return direction or investment quality.",
      },
      {
        icon: "i-chart",
        title: "Volatility Monitoring",
        found: `Break-masked 50-day volatility peaked at ${ML.fmtPct(ap.peakVol50)} for ASIANPAINT and ${ML.fmtPct(rel.peakVol50)} for RELIANCE. Latest 20-day values are ${ML.fmtPct(ap.latestVol20)} and ${ML.fmtPct(rel.latestVol20)}.`,
        action: "Maintain rolling 20- and 50-day volatility views and flag regime changes instead of relying on full-period averages.",
        why: "Risk is not constant. Crisis periods produce several times the volatility of calm periods, so a single average can mislead monitoring.",
      },
      {
        icon: "i-warning",
        title: "Drawdown Monitoring",
        found: `Raw maximum drawdowns are ${ML.fmtPct(ap.rawMaxDrawdown)} and ${ML.fmtPct(rel.rawMaxDrawdown)}; deepest segmented drawdowns are ${ML.fmtPct(ap.deepestSegmentedDrawdown)} and ${ML.fmtPct(rel.deepestSegmentedDrawdown)}.`,
        action: "Track drawdown within corporate-action segments and record peak, trough and recovery dates separately.",
        why: "Raw drawdowns cross price resets and are not comparable. Segment-aware monitoring isolates genuine declines such as RELIANCE's 2008 crisis.",
      },
      {
        icon: "i-database",
        title: "Data Quality Improvement",
        found: `There are 4 suspected breaks, 5,700 missing Trades, 1,023 missing Deliverable Volume values, 6 deliverable-volume contradictions and 17 percentage inconsistencies. Turnover is about 100,000× Volume × VWAP.`,
        action: "Obtain verified split/bonus adjustment factors, reconcile Turnover units, and validate delivery fields against an independent source.",
        why: "Adjusted prices and reconciled activity fields would make returns, volatility, drawdowns and liquidity comparisons more reliable.",
      },
    ];

    grid.innerHTML = recommendations.map((item) => `
      <article class="rec-card">
        <div class="rec-top">
          <span class="rec-icon"><svg><use href="#${item.icon}"></use></svg></span>
          <h3>${item.title}</h3>
        </div>
        <div class="rec-block">
          <span>What we found</span>
          <p>${item.found}</p>
        </div>
        <div class="rec-block">
          <span>Decision to consider</span>
          <p>${item.action}</p>
        </div>
        <div class="rec-block">
          <span>Why it helps</span>
          <p>${item.why}</p>
        </div>
      </article>
    `).join("");
  }

  /* -------------------------------- Render -------------------------------- */
  function render(view) {
    if (!ML.state.data) return;
    switch (view) {
      case "overview":
        renderSnapshot();
        break;
      case "comparison":
        renderComparisonTable();
        break;
      case "price":
        renderMaNote();
        break;
      case "returns":
        renderDistributionNote();
        renderReturnStats();
        renderMonthlyHeatmap();
        break;
      case "risk":
        renderSegmentTable();
        break;
      case "correlation":
        renderCorrelationHeatmaps();
        renderRelationshipTable();
        renderCrossScatterNote();
        break;
      case "insights":
        renderInsights();
        renderRecommendations();
        break;
      default:
        break;
    }
  }

  window.MarketLensDashboard = { render };
})();
