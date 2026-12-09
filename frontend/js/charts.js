/* ==========================================================================
   MarketLens — Chart.js renderers
   All charts are built from the verified static JSON data layer.
   ========================================================================== */

(function () {
  "use strict";

  const ML = window.MarketLens;
  const charts = new Map();
  let reducedMotion = false;

  if (window.matchMedia) {
    reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  }

  function themeColors() {
    return {
      text: ML.cssVar("--text"),
      text2: ML.cssVar("--text-2"),
      muted: ML.cssVar("--muted"),
      faint: ML.cssVar("--faint"),
      grid: ML.cssVar("--chart-grid"),
      border: ML.cssVar("--border"),
      borderStrong: ML.cssVar("--border-strong"),
      accent: ML.cssVar("--accent"),
      rel: ML.cssVar("--rel"),
      ap: ML.cssVar("--ap"),
      pos: ML.cssVar("--pos"),
      neg: ML.cssVar("--neg"),
      warn: ML.cssVar("--warn"),
      tooltip: ML.cssVar("--chart-tooltip"),
      tooltipBorder: ML.cssVar("--chart-tooltip-border"),
      surface: ML.cssVar("--surface"),
      bg: ML.cssVar("--bg"),
      bodyFont: getComputedStyle(document.body).fontFamily,
    };
  }

  function applyDefaults(colors) {
    Chart.defaults.font.family = colors.bodyFont;
    Chart.defaults.font.size = 10.5;
    Chart.defaults.color = colors.muted;
    Chart.defaults.borderColor = colors.grid;
    Chart.defaults.animation.duration = reducedMotion ? 0 : 480;
    Chart.defaults.animation.easing = "easeOutQuart";
  }

  function tooltipConfig(colors, callbacks = {}) {
    return {
      enabled: true,
      backgroundColor: colors.tooltip,
      titleColor: colors.text,
      bodyColor: colors.text2,
      footerColor: colors.muted,
      borderColor: colors.tooltipBorder,
      borderWidth: 1,
      padding: 10,
      cornerRadius: 8,
      displayColors: true,
      boxWidth: 8,
      boxHeight: 8,
      boxPadding: 4,
      titleFont: { size: 11, weight: "600" },
      bodyFont: { size: 10.5 },
      footerFont: { size: 9.5, style: "italic" },
      callbacks,
    };
  }

  function legendConfig(colors, display = false, pointStyle = "line") {
    return {
      display,
      position: "top",
      align: "end",
      labels: {
        color: colors.muted,
        usePointStyle: true,
        pointStyle,
        boxWidth: pointStyle === "line" ? 16 : 9,
        boxHeight: pointStyle === "line" ? 2 : 9,
        padding: 12,
        font: { size: 9.5, weight: "500" },
      },
    };
  }

  function baseOptions(colors, options = {}) {
    return {
      responsive: true,
      maintainAspectRatio: false,
      interaction: options.interaction || { mode: "index", intersect: false },
      layout: { padding: { top: 6, right: 8, bottom: 0, left: 0 } },
      plugins: {
        legend: legendConfig(colors, options.legend || false, options.legendPointStyle || "line"),
        tooltip: tooltipConfig(colors, options.tooltip || {}),
      },
      scales: options.scales || {},
      elements: {
        line: { borderCapStyle: "round", borderJoinStyle: "round" },
        point: { radius: 0 },
      },
    };
  }

  function xCategory(colors, options = {}) {
    return {
      type: "category",
      grid: { display: false, drawTicks: false },
      border: { display: false },
      ticks: {
        color: colors.muted,
        font: { size: 9.5 },
        maxRotation: 0,
        autoSkip: true,
        maxTicksLimit: options.maxTicksLimit || 8,
        padding: 4,
        callback: options.callback,
      },
      title: options.title
        ? { display: true, text: options.title, color: colors.faint, font: { size: 9.5 } }
        : undefined,
    };
  }

  function yLinear(colors, options = {}) {
    return {
      type: "linear",
      beginAtZero: options.beginAtZero || false,
      min: options.min,
      max: options.max,
      suggestedMin: options.suggestedMin,
      suggestedMax: options.suggestedMax,
      grid: {
        color: (context) => (context.tick && context.tick.value === 0 ? colors.borderStrong : colors.grid),
        drawTicks: false,
      },
      border: { display: false },
      ticks: {
        color: colors.muted,
        font: { size: 9.5 },
        maxTicksLimit: options.maxTicksLimit || 6,
        padding: 6,
        callback: options.callback,
      },
      title: options.title
        ? { display: true, text: options.title, color: colors.faint, font: { size: 9.5 } }
        : undefined,
    };
  }

  function yLog(colors, options = {}) {
    return {
      type: "logarithmic",
      min: options.min,
      grid: { color: colors.grid, drawTicks: false },
      border: { display: false },
      ticks: {
        color: colors.muted,
        font: { size: 9.5 },
        maxTicksLimit: options.maxTicksLimit || 6,
        padding: 6,
        callback: options.callback,
      },
      title: options.title
        ? { display: true, text: options.title, color: colors.faint, font: { size: 9.5 } }
        : undefined,
    };
  }

  function xLinear(colors, options = {}) {
    return {
      type: "linear",
      min: options.min,
      max: options.max,
      grid: {
        color: (context) => (context.tick && context.tick.value === 0 ? colors.borderStrong : colors.grid),
        drawTicks: false,
      },
      border: { display: false },
      ticks: {
        color: colors.muted,
        font: { size: 9.5 },
        maxTicksLimit: options.maxTicksLimit || 6,
        padding: 6,
        callback: options.callback,
      },
      title: options.title
        ? { display: true, text: options.title, color: colors.faint, font: { size: 9.5 } }
        : undefined,
    };
  }

  function moneyTick(value) {
    return "₹" + ML.fmtCompact(value);
  }

  function percentTick(value) {
    return ML.fmtPct(value, 0);
  }

  function yearTick(value) {
    const label = this.getLabelForValue(value);
    return label ? String(label).slice(0, 4) : "";
  }

  function lineDataset(label, data, color, options = {}) {
    return {
      label,
      data,
      borderColor: color,
      backgroundColor: options.fill
        ? ML.withAlpha(color, options.fillAlpha ?? 0.14)
        : color,
      borderWidth: options.borderWidth ?? 2,
      pointRadius: options.pointRadius ?? 0,
      pointHoverRadius: options.pointHoverRadius ?? 4,
      pointHitRadius: options.pointHitRadius ?? 8,
      pointBackgroundColor: color,
      pointBorderColor: color,
      tension: options.tension ?? 0,
      fill: options.fill || false,
      borderDash: options.borderDash || [],
      spanGaps: options.spanGaps || false,
      order: options.order || 0,
    };
  }

  function breakPlugin(selectedCompanies) {
    return {
      id: "breakMarkers",
      afterDatasetsDraw(chart) {
        const data = ML.state.data;
        if (!data) return;
        const { ctx, chartArea, scales } = chart;
        const xScale = scales.x;
        if (!xScale || !chart.data.labels) return;
        const labels = chart.data.labels;
        ctx.save();
        data.breaks
          .filter((item) => selectedCompanies.includes(item.symbol))
          .forEach((item) => {
            const index = labels.indexOf(item.date);
            if (index < 0) return;
            const x = xScale.getPixelForValue(index);
            if (!Number.isFinite(x) || x < chartArea.left || x > chartArea.right) return;
            const color = ML.companyColor(item.symbol);
            ctx.strokeStyle = ML.withAlpha(color, 0.42);
            ctx.lineWidth = 1;
            ctx.setLineDash([4, 4]);
            ctx.beginPath();
            ctx.moveTo(x, chartArea.top);
            ctx.lineTo(x, chartArea.bottom);
            ctx.stroke();
            ctx.setLineDash([]);
            ctx.fillStyle = color;
            ctx.beginPath();
            ctx.arc(x, chartArea.top + 5, 2.4, 0, Math.PI * 2);
            ctx.fill();
          });
        ctx.restore();
      },
    };
  }

  function regressionLine(points) {
    if (!points.length) return null;
    let sumX = 0;
    let sumY = 0;
    points.forEach((point) => {
      sumX += point.x;
      sumY += point.y;
    });
    const meanX = sumX / points.length;
    const meanY = sumY / points.length;
    let covariance = 0;
    let varianceX = 0;
    points.forEach((point) => {
      covariance += (point.x - meanX) * (point.y - meanY);
      varianceX += (point.x - meanX) ** 2;
    });
    if (!varianceX) return null;
    const slope = covariance / varianceX;
    const intercept = meanY - slope * meanX;
    const minX = -0.1;
    const maxX = 0.1;
    return [
      { x: minX, y: intercept + slope * minX },
      { x: maxX, y: intercept + slope * maxX },
    ];
  }

  function makeChart(id, config) {
    const canvas = document.getElementById(id);
    if (!canvas) return null;
    const existing = Chart.getChart(canvas);
    if (existing) existing.destroy();
    const chart = new Chart(canvas, config);
    charts.set(id, chart);
    return chart;
  }

  function destroyAll() {
    charts.forEach((chart) => {
      try {
        chart.destroy();
      } catch (error) {
        console.warn("Could not destroy chart", error);
      }
    });
    charts.clear();
  }

  function resizeAll() {
    charts.forEach((chart) => {
      try {
        chart.resize();
      } catch (error) {
        /* Ignore resize during teardown. */
      }
    });
  }

  /* ------------------------------- Price --------------------------------- */
  function renderPriceChart() {
    const data = ML.state.data;
    if (!data) return;
    const selected = ML.selectedCompanies();
    const colors = themeColors();
    const labels = data.series.dates;

    const datasets = selected.map((symbol) =>
      lineDataset(symbol, data.series[symbol].close, ML.companyColor(symbol), {
        borderWidth: 2.2,
      })
    );

    const options = baseOptions(colors, {
      interaction: { mode: "index", intersect: false },
      scales: {
        x: xCategory(colors, { maxTicksLimit: 9, callback: yearTick }),
        y: yLinear(colors, {
          callback: moneyTick,
          title: "Close (₹)",
          maxTicksLimit: 6,
        }),
      },
      tooltip: {
        callbacks: {
          title: (items) => (items.length ? ML.fmtDate(labels[items[0].dataIndex]) : ""),
          label: (context) => `${context.dataset.label}: ${ML.fmtCurrency(context.parsed.y)}`,
          afterLabel: (context) => {
            const symbol = context.dataset.label;
            const value = data.series[symbol].dailyReturn[context.dataIndex];
            return value === null || value === undefined
              ? ""
              : `Daily return: ${ML.fmtSignedPct(value)}`;
          },
        },
      },
    });

    makeChart("priceChart", {
      type: "line",
      data: { labels, datasets },
      options,
      plugins: [breakPlugin(selected)],
    });
  }

  /* --------------------------- Moving averages --------------------------- */
  function renderMaChart() {
    const data = ML.state.data;
    if (!data) return;
    const colors = themeColors();
    const company = ML.resolveCompany(ML.state.maCompany);
    const series = data.series[company];
    const labels = data.series.dates;
    const primary = ML.companyColor(company);
    const violet = ML.state.theme === "dark" ? "#c084fc" : "#7c3aed";

    const datasets = [
      lineDataset("Close", series.close, primary, { borderWidth: 2.2 }),
      lineDataset("20D MA", series.ma20, colors.accent, { borderWidth: 1.25 }),
      lineDataset("50D MA", series.ma50, violet, { borderWidth: 1.25 }),
      lineDataset("200D MA", series.ma200, colors.warn, { borderWidth: 1.35 }),
    ];

    const options = baseOptions(colors, {
      legend: true,
      legendPointStyle: "line",
      interaction: { mode: "index", intersect: false },
      scales: {
        x: xCategory(colors, { maxTicksLimit: 8, callback: yearTick }),
        y: yLinear(colors, { callback: moneyTick, title: "Price (₹)", maxTicksLimit: 6 }),
      },
      tooltip: {
        callbacks: {
          title: (items) => (items.length ? ML.fmtDate(labels[items[0].dataIndex]) : ""),
          label: (context) =>
            context.parsed.y === null || context.parsed.y === undefined
              ? `${context.dataset.label}: —`
              : `${context.dataset.label}: ${ML.fmtCurrency(context.parsed.y)}`,
        },
      },
    });

    makeChart("maChart", {
      type: "line",
      data: { labels, datasets },
      options,
      plugins: [breakPlugin([company])],
    });
  }

  /* ------------------------------- Volume -------------------------------- */
  function renderVolumeChart() {
    const data = ML.state.data;
    if (!data) return;
    const colors = themeColors();
    const selected = ML.selectedCompanies();
    const labels = data.series.dates;

    const datasets = selected.map((symbol) =>
      lineDataset(
        symbol,
        data.series[symbol].volume90,
        ML.companyColor(symbol),
        { borderWidth: 2, spanGaps: true, pointHoverRadius: 4 }
      )
    );

    const options = baseOptions(colors, {
      legend: true,
      legendPointStyle: "line",
      interaction: { mode: "index", intersect: false },
      scales: {
        x: xCategory(colors, { maxTicksLimit: 8, callback: yearTick }),
        y: yLog(colors, {
          min: 1000,
          callback: (value) => ML.fmtCompact(value),
          title: "90D avg volume",
          maxTicksLimit: 6,
        }),
      },
      tooltip: {
        callbacks: {
          title: (items) => (items.length ? ML.fmtDate(labels[items[0].dataIndex]) : ""),
          label: (context) =>
            context.parsed.y === null
              ? `${context.dataset.label}: —`
              : `${context.dataset.label}: ${ML.fmtVolume(context.parsed.y)} shares`,
        },
      },
    });

    makeChart("volumeChart", {
      type: "line",
      data: { labels, datasets },
      options,
      plugins: [breakPlugin(selected)],
    });
  }

  /* --------------------------- Distribution ------------------------------ */
  function renderDistributionChart() {
    const data = ML.state.data;
    if (!data) return;
    const colors = themeColors();
    const selected = ML.selectedCompanies();
    if (!selected.length) return;
    const histogram = data.companies[selected[0]].histogram.raw;
    const centers = histogram.edges.slice(0, -1).map(
      (edge, index) => (edge + histogram.edges[index + 1]) / 2
    );
    const labels = centers.map((center) => ML.fmtPct(center, 1));

    const datasets = selected.map((symbol) => {
      const color = ML.companyColor(symbol);
      const company = data.companies[symbol];
      return {
        type: "bar",
        label: symbol,
        data: company.histogram.raw.counts,
        backgroundColor: ML.withAlpha(color, 0.52),
        borderColor: color,
        borderWidth: 1,
        borderRadius: 2,
        categoryPercentage: 0.78,
        barPercentage: 0.86,
        maxBarThickness: 16,
      };
    });

    const options = baseOptions(colors, {
      interaction: { mode: "index", intersect: false },
      scales: {
        x: xCategory(colors, {
          maxTicksLimit: 9,
          callback(value) {
            const label = this.getLabelForValue(value);
            return label;
          },
        }),
        y: yLinear(colors, {
          beginAtZero: true,
          callback: (value) => ML.fmtInt(value),
          title: "Trading days",
          maxTicksLimit: 6,
        }),
      },
      tooltip: {
        callbacks: {
          title: (items) => (items.length ? `Return bin ${items[0].label}` : ""),
          label: (context) => `${context.dataset.label}: ${ML.fmtInt(context.parsed.y)} days`,
          footer: () => "Bin width: 0.5 percentage points",
        },
      },
    });

    makeChart("distributionChart", {
      type: "bar",
      data: { labels, datasets },
      options,
    });
  }

  /* --------------------------- Annual returns ---------------------------- */
  function renderAnnualReturnsChart() {
    const data = ML.state.data;
    if (!data) return;
    const colors = themeColors();
    const selected = ML.selectedCompanies();
    if (!selected.length) return;
    const reference = data.companies[selected[0]].annual;
    const labels = reference.map((item) => (item.partial ? `${item.year}*` : String(item.year)));

    const datasets = selected.map((symbol) => {
      const color = ML.companyColor(symbol);
      const annual = data.companies[symbol].annual;
      return {
        type: "bar",
        label: symbol,
        data: annual.map((item) => item.value),
        backgroundColor: annual.map((item) => ML.withAlpha(color, item.partial ? 0.32 : 0.72)),
        borderColor: annual.map((item) => color),
        borderWidth: annual.map((item) => (item.partial ? 1.4 : 0)),
        borderRadius: 3,
        categoryPercentage: 0.72,
        barPercentage: 0.84,
        maxBarThickness: 14,
      };
    });

    const options = baseOptions(colors, {
      interaction: { mode: "index", intersect: false },
      scales: {
        x: xCategory(colors, {
          maxTicksLimit: 12,
          callback(value) {
            return this.getLabelForValue(value);
          },
        }),
        y: yLinear(colors, {
          beginAtZero: true,
          callback: percentTick,
          title: "Calendar-year return",
          maxTicksLimit: 6,
        }),
      },
      tooltip: {
        callbacks: {
          title: (items) => {
            if (!items.length) return "";
            const label = items[0].label;
            return label === "2021*" ? "2021 (partial: Jan–Apr)" : label;
          },
          label: (context) =>
            `${context.dataset.label}: ${ML.fmtSignedPct(context.parsed.y)}`,
          afterLabel: (context) => {
            const symbol = context.dataset.label;
            const year = Number(context.label.replace("*", ""));
            const breaks = data.companies[symbol].metrics.breakYears || [];
            return breaks.includes(year)
              ? "Contains a suspected corporate-action break"
              : "";
          },
        },
      },
    });

    makeChart("annualReturnsChart", {
      type: "bar",
      data: { labels, datasets },
      options,
    });
  }

  /* --------------------------- Rolling volatility ------------------------ */
  function renderRollingVolChart() {
    const data = ML.state.data;
    if (!data) return;
    const colors = themeColors();
    const selected = ML.selectedCompanies();
    const labels = data.series.dates;
    const datasets = [];

    selected.forEach((symbol) => {
      const color = ML.companyColor(symbol);
      datasets.push(
        lineDataset(`${symbol} 20D`, data.series[symbol].vol20, color, {
          borderWidth: 1.8,
          spanGaps: true,
        })
      );
      datasets.push(
        lineDataset(`${symbol} 50D`, data.series[symbol].vol50, color, {
          borderWidth: 1.4,
          borderDash: [5, 4],
          spanGaps: true,
        })
      );
    });

    const options = baseOptions(colors, {
      interaction: { mode: "index", intersect: false },
      scales: {
        x: xCategory(colors, { maxTicksLimit: 9, callback: yearTick }),
        y: yLinear(colors, {
          beginAtZero: true,
          callback: percentTick,
          title: "Annualized volatility",
          maxTicksLimit: 6,
        }),
      },
      tooltip: {
        callbacks: {
          title: (items) => (items.length ? ML.fmtDate(labels[items[0].dataIndex]) : ""),
          label: (context) =>
            context.parsed.y === null
              ? `${context.dataset.label}: —`
              : `${context.dataset.label}: ${ML.fmtPct(context.parsed.y)}`,
          footer: () => "Break-day returns are masked before rolling volatility is calculated.",
        },
      },
    });

    makeChart("rollingVolChart", {
      type: "line",
      data: { labels, datasets },
      options,
      plugins: [breakPlugin(selected)],
    });
  }

  /* ------------------------------- Drawdown ------------------------------ */
  function renderDrawdownChart() {
    const data = ML.state.data;
    if (!data) return;
    const colors = themeColors();
    const selected = ML.selectedCompanies();
    const labels = data.series.dates;

    const datasets = selected.map((symbol) =>
      lineDataset(symbol, data.series[symbol].rawDrawdown, ML.companyColor(symbol), {
        borderWidth: 1.5,
        fill: selected.length === 1,
        fillAlpha: 0.12,
      })
    );

    const options = baseOptions(colors, {
      legend: true,
      legendPointStyle: "line",
      interaction: { mode: "index", intersect: false },
      scales: {
        x: xCategory(colors, { maxTicksLimit: 9, callback: yearTick }),
        y: yLinear(colors, {
          min: -1,
          max: 0,
          callback: percentTick,
          title: "Drawdown from peak",
          maxTicksLimit: 6,
        }),
      },
      tooltip: {
        callbacks: {
          title: (items) => (items.length ? ML.fmtDate(labels[items[0].dataIndex]) : ""),
          label: (context) =>
            context.parsed.y === null
              ? `${context.dataset.label}: —`
              : `${context.dataset.label}: ${ML.fmtPct(context.parsed.y)}`,
          footer: () => "Raw drawdowns cross unadjusted corporate-action price resets.",
        },
      },
    });

    makeChart("drawdownChart", {
      type: "line",
      data: { labels, datasets },
      options,
      plugins: [breakPlugin(selected)],
    });
  }

  /* --------------------------- Segment drawdown -------------------------- */
  function renderSegmentDrawdownChart() {
    const data = ML.state.data;
    if (!data) return;
    const colors = themeColors();
    const selected = ML.selectedCompanies();
    const labels = ["S1", "S2", "S3"];

    const datasets = selected.map((symbol) => {
      const color = ML.companyColor(symbol);
      const segments = data.segments.filter((item) => item.symbol === symbol);
      return {
        type: "bar",
        label: symbol,
        data: labels.map((label, index) => {
          const segment = segments.find((item) => item.segment === index + 1);
          return segment ? segment.max_drawdown : null;
        }),
        backgroundColor: ML.withAlpha(color, 0.58),
        borderColor: color,
        borderWidth: 1,
        borderRadius: 3,
        categoryPercentage: 0.68,
        barPercentage: 0.82,
        maxBarThickness: 24,
      };
    });

    const options = baseOptions(colors, {
      legend: true,
      legendPointStyle: "rect",
      interaction: { mode: "index", intersect: false },
      scales: {
        x: xCategory(colors, {
          maxTicksLimit: 3,
          callback(value) {
            return this.getLabelForValue(value);
          },
        }),
        y: yLinear(colors, {
          max: 0,
          callback: percentTick,
          title: "Maximum drawdown",
          maxTicksLimit: 6,
        }),
      },
      tooltip: {
        callbacks: {
          title: (items) => (items.length ? `Segment ${items[0].label}` : ""),
          label: (context) => `${context.dataset.label}: ${ML.fmtPct(context.parsed.y)}`,
          footer: (items) => {
            if (!items.length) return "";
            const datasetIndex = items[0].datasetIndex;
            const dataIndex = items[0].dataIndex;
            const symbol = selected[datasetIndex];
            const segment = data.segments.find(
              (item) => item.symbol === symbol && item.segment === dataIndex + 1
            );
            if (!segment) return "";
            return `${ML.fmtDate(segment.start)} to ${ML.fmtDate(segment.end)} · Peak ${ML.fmtDate(segment.peak_date)} · Trough ${ML.fmtDate(segment.trough_date)}`;
          },
        },
      },
    });

    makeChart("segmentDrawdownChart", {
      type: "bar",
      data: { labels, datasets },
      options,
    });
  }

  /* ---------------------------- Risk / return ---------------------------- */
  function renderRiskReturnChart() {
    const data = ML.state.data;
    if (!data) return;
    const colors = themeColors();
    const companies = data.meta.companies;
    const points = companies.map((symbol) => {
      const metrics = data.companies[symbol].metrics;
      return {
        x: metrics.annualizedVolExBreak,
        y: metrics.comparableAnnualMean,
        symbol,
        metrics,
      };
    });

    const options = baseOptions(colors, {
      interaction: { mode: "nearest", intersect: true },
      scales: {
        x: xLinear(colors, {
          callback: percentTick,
          title: "Break-excluded annualized volatility",
          maxTicksLimit: 6,
        }),
        y: yLinear(colors, {
          callback: percentTick,
          title: "Comparable average annual return",
          maxTicksLimit: 6,
        }),
      },
      tooltip: {
        callbacks: {
          title: (items) => (items.length ? items[0].raw.symbol : ""),
          label: (context) => {
            const raw = context.raw;
            return [
              `Comparable annual return: ${ML.fmtPct(raw.metrics.comparableAnnualMean)}`,
              `Break-excluded volatility: ${ML.fmtPct(raw.metrics.annualizedVolExBreak)}`,
            ];
          },
          footer: (items) => {
            if (!items.length) return "";
            const metrics = items[0].raw.metrics;
            return `${metrics.annualPositive}/${metrics.annualCountFull} positive full years · Segmented DD ${ML.fmtPct(metrics.deepestSegmentedDrawdown)}`;
          },
        },
      },
    });

    const chart = makeChart("riskReturnChart", {
      type: "scatter",
      data: {
        datasets: [{
          label: "Companies",
          data: points,
          pointRadius: 8,
          pointHoverRadius: 10,
          pointBorderWidth: 2,
          pointBackgroundColor: points.map((point) => ML.companyColor(point.symbol)),
          pointBorderColor: points.map((point) => ML.withAlpha(ML.companyColor(point.symbol), 0.35)),
          showLine: false,
        }],
      },
      options,
      plugins: [{
        id: "riskReturnLabels",
        afterDatasetsDraw(chartInstance) {
          const { ctx } = chartInstance;
          const meta = chartInstance.getDatasetMeta(0);
          ctx.save();
          ctx.font = "600 10px " + colors.bodyFont;
          meta.data.forEach((element, index) => {
            const point = points[index];
            ctx.fillStyle = ML.companyColor(point.symbol);
            ctx.fillText(point.symbol, element.x + 11, element.y - 8);
          });
          ctx.restore();
        },
      }],
    });

    if (chart) {
      chart.update("none");
    }
  }

  /* --------------------------- Cross-company ----------------------------- */
  function renderCrossScatterChart() {
    const data = ML.state.data;
    if (!data) return;
    const colors = themeColors();
    const dates = data.series.dates;
    const apReturns = data.series.ASIANPAINT.dailyReturn;
    const relReturns = data.series.RELIANCE.dailyReturn;
    const points = [];

    for (let index = 0; index < dates.length; index += 1) {
      const x = apReturns[index];
      const y = relReturns[index];
      if (x === null || y === null) continue;
      if (Math.abs(x) > 0.1 || Math.abs(y) > 0.1) continue;
      points.push({ x, y, date: dates[index] });
    }

    const line = regressionLine(points);
    const datasets = [{
      label: "Daily pairs",
      data: points,
      pointRadius: 1.35,
      pointHoverRadius: 4,
      pointHitRadius: 6,
      pointBackgroundColor: ML.withAlpha(colors.accent, 0.32),
      pointBorderWidth: 0,
      showLine: false,
    }];

    if (line) {
      datasets.push({
        type: "line",
        label: "Linear trend",
        data: line,
        borderColor: ML.withAlpha(colors.text2, 0.42),
        borderWidth: 1.4,
        borderDash: [5, 4],
        pointRadius: 0,
        pointHoverRadius: 0,
        fill: false,
      });
    }

    const options = baseOptions(colors, {
      interaction: { mode: "nearest", intersect: true },
      scales: {
        x: xLinear(colors, {
          min: -0.1,
          max: 0.1,
          callback: percentTick,
          title: "ASIANPAINT daily return",
          maxTicksLimit: 6,
        }),
        y: yLinear(colors, {
          min: -0.1,
          max: 0.1,
          callback: percentTick,
          title: "RELIANCE daily return",
          maxTicksLimit: 6,
        }),
      },
      tooltip: {
        callbacks: {
          title: (items) => (items.length ? ML.fmtDate(items[0].raw.date) : ""),
          label: (context) => [
            `ASIANPAINT: ${ML.fmtSignedPct(context.raw.x)}`,
            `RELIANCE: ${ML.fmtSignedPct(context.raw.y)}`,
          ],
        },
      },
    });
    options.plugins.tooltip.filter = (item) => item.datasetIndex === 0;

    makeChart("crossScatterChart", {
      type: "scatter",
      data: { datasets },
      options,
    });
  }

  /* --------------------------- Volume scatter ---------------------------- */
  function buildVolumePoints(company, absolute) {
    const data = ML.state.data;
    const dates = data.series.dates;
    const volume = data.series[company].volume;
    const returns = data.series[company].dailyReturn;
    const points = [];
    for (let index = 0; index < dates.length; index += 1) {
      const value = returns[index];
      if (value === null || value === undefined) continue;
      if (volume[index] === null || volume[index] === undefined || volume[index] <= 0) continue;
      if (Math.abs(value) > 0.1) continue;
      points.push({
        x: volume[index],
        y: absolute ? Math.abs(value) : value,
        date: dates[index],
      });
    }
    return points;
  }

  function renderVolumeScatterCharts() {
    const data = ML.state.data;
    if (!data) return;
    const colors = themeColors();
    const company = ML.resolveCompany(ML.state.volumeCorrCompany);
    const color = ML.companyColor(company);
    const relationships = data.correlation.relationships[company];
    const signedPoints = buildVolumePoints(company, false);
    const absolutePoints = buildVolumePoints(company, true);

    const volumeScale = () => yLog(colors, {
      min: 1000,
      callback: (value) => ML.fmtCompact(value),
      title: "Daily volume (log scale)",
      maxTicksLimit: 6,
    });

    const signedOptions = baseOptions(colors, {
      interaction: { mode: "nearest", intersect: true },
      scales: {
        x: volumeScale(),
        y: yLinear(colors, {
          min: -0.1,
          max: 0.1,
          callback: percentTick,
          title: "Signed daily return",
          maxTicksLimit: 6,
        }),
      },
      tooltip: {
        callbacks: {
          title: (items) => (items.length ? ML.fmtDate(items[0].raw.date) : ""),
          label: (context) => [
            `Volume: ${ML.fmtVolume(context.raw.x)} shares`,
            `Daily return: ${ML.fmtSignedPct(context.raw.y)}`,
          ],
        },
      },
    });

    const absoluteOptions = baseOptions(colors, {
      interaction: { mode: "nearest", intersect: true },
      scales: {
        x: volumeScale(),
        y: yLinear(colors, {
          min: 0,
          max: 0.1,
          callback: percentTick,
          title: "Absolute daily return",
          maxTicksLimit: 6,
        }),
      },
      tooltip: {
        callbacks: {
          title: (items) => (items.length ? ML.fmtDate(items[0].raw.date) : ""),
          label: (context) => [
            `Volume: ${ML.fmtVolume(context.raw.x)} shares`,
            `Absolute return: ${ML.fmtPct(context.raw.y)}`,
          ],
        },
      },
    });

    makeChart("volumeReturnChart", {
      type: "scatter",
      data: {
        datasets: [{
          label: `${company} daily return`,
          data: signedPoints,
          pointRadius: 1.2,
          pointHoverRadius: 4,
          pointHitRadius: 5,
          pointBackgroundColor: ML.withAlpha(color, 0.28),
          pointBorderWidth: 0,
        }],
      },
      options: signedOptions,
    });

    makeChart("volumeAbsReturnChart", {
      type: "scatter",
      data: {
        datasets: [{
          label: `${company} absolute return`,
          data: absolutePoints,
          pointRadius: 1.2,
          pointHoverRadius: 4,
          pointHitRadius: 5,
          pointBackgroundColor: ML.withAlpha(color, 0.28),
          pointBorderWidth: 0,
        }],
      },
      options: absoluteOptions,
    });

    const signedPill = document.getElementById("volReturnPill");
    const absolutePill = document.getElementById("volAbsReturnPill");
    const note = document.getElementById("volumeCorrNote");
    if (signedPill) {
      signedPill.textContent = `r = ${Number(relationships.returnVolumePearson).toFixed(4)}`;
    }
    if (absolutePill) {
      absolutePill.textContent = `r = ${Number(relationships.absReturnVolume).toFixed(4)}`;
    }
    if (note) {
      note.textContent = `${company}: volume–signed-return correlation ${Number(relationships.returnVolumePearson).toFixed(4)}; volume–absolute-return correlation ${Number(relationships.absReturnVolume).toFixed(4)}. Busier days tend to have larger moves, but volume does not reliably indicate direction.`;
    }
  }

  /* -------------------------------- Render ------------------------------- */
  function render(view) {
    if (!window.Chart) {
      console.error("Chart.js is not available.");
      return;
    }
    const data = ML.state.data;
    if (!data) return;
    const colors = themeColors();
    applyDefaults(colors);

    switch (view) {
      case "price":
        renderPriceChart();
        renderMaChart();
        renderVolumeChart();
        break;
      case "returns":
        renderDistributionChart();
        renderAnnualReturnsChart();
        break;
      case "risk":
        renderRollingVolChart();
        renderDrawdownChart();
        renderSegmentDrawdownChart();
        break;
      case "correlation":
        renderCrossScatterChart();
        renderVolumeScatterCharts();
        break;
      case "comparison":
        renderRiskReturnChart();
        break;
      default:
        break;
    }
  }

  window.MarketLensCharts = {
    render,
    destroyAll,
    resizeAll,
    charts,
  };
})();
