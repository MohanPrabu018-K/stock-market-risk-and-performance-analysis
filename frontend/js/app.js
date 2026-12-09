/* ==========================================================================
   MarketLens — application shell
   Navigation, theme, filters, shared state and formatting helpers.
   ========================================================================== */

(function () {
  "use strict";

  const VIEWS = new Set([
    "overview", "comparison", "price", "returns", "risk",
    "correlation", "insights", "about",
  ]);

  const state = {
    data: null,
    currentView: "overview",
    company: "both",
    theme: "dark",
    maCompany: "RELIANCE",
    monthlyCompany: "ASIANPAINT",
    volumeCorrCompany: "RELIANCE",
    ready: false,
  };

  const numberFormat = new Intl.NumberFormat("en-US", {
    maximumFractionDigits: 2,
  });
  const integerFormat = new Intl.NumberFormat("en-US", {
    maximumFractionDigits: 0,
  });

  const els = {};

  function cacheElements() {
    els.main = document.getElementById("main-content");
    els.sidebar = document.getElementById("sidebar");
    els.overlay = document.getElementById("sidebarOverlay");
    els.menuBtn = document.getElementById("menuBtn");
    els.sidebarClose = document.getElementById("sidebarClose");
    els.themeToggle = document.getElementById("themeToggle");
    els.companyFilter = document.getElementById("companyFilter");
    els.navLinks = Array.from(document.querySelectorAll(".nav-link"));
    els.views = Array.from(document.querySelectorAll(".view"));
    els.priceFilterStatus = document.getElementById("priceFilterStatus");
    els.returnsFilterStatus = document.getElementById("returnsFilterStatus");
    els.riskFilterStatus = document.getElementById("riskFilterStatus");
    els.drawdownFilterStatus = document.getElementById("drawdownFilterStatus");
    els.maTabs = document.getElementById("maTabs");
    els.monthlyTabs = document.getElementById("monthlyTabs");
    els.volumeCorrTabs = document.getElementById("volumeCorrTabs");
  }

  /* ----------------------------- Formatting ------------------------------ */
  function fmtNum(value, digits = 2) {
    if (value === null || value === undefined || !Number.isFinite(Number(value))) {
      return "—";
    }
    return Number(value).toLocaleString("en-US", {
      minimumFractionDigits: digits,
      maximumFractionDigits: digits,
    });
  }

  function fmtInt(value) {
    if (value === null || value === undefined || !Number.isFinite(Number(value))) {
      return "—";
    }
    return integerFormat.format(Number(value));
  }

  function fmtCurrency(value, digits = 2) {
    if (value === null || value === undefined || !Number.isFinite(Number(value))) {
      return "—";
    }
    return "₹" + fmtNum(value, digits);
  }

  function fmtPct(value, digits = 2, signed = false) {
    if (value === null || value === undefined || !Number.isFinite(Number(value))) {
      return "—";
    }
    const pct = Number(value) * 100;
    const sign = signed && pct > 0 ? "+" : "";
    return sign + pct.toFixed(digits) + "%";
  }

  function fmtSignedPct(value, digits = 2) {
    return fmtPct(value, digits, true);
  }

  function fmtCompact(value) {
    const number = Number(value);
    if (!Number.isFinite(number)) return "—";
    const abs = Math.abs(number);
    if (abs >= 1e9) return (number / 1e9).toFixed(2).replace(/\.?0+$/, "") + "B";
    if (abs >= 1e6) return (number / 1e6).toFixed(2).replace(/\.?0+$/, "") + "M";
    if (abs >= 1e3) return (number / 1e3).toFixed(1).replace(/\.0$/, "") + "K";
    return number.toLocaleString("en-US", { maximumFractionDigits: 0 });
  }

  function fmtVolume(value) {
    return fmtCompact(value);
  }

  function parseDate(value) {
    if (!value) return null;
    const date = new Date(value + "T00:00:00");
    return Number.isNaN(date.getTime()) ? null : date;
  }

  function fmtDate(value) {
    const date = parseDate(value);
    if (!date) return "—";
    return date.toLocaleDateString("en-GB", {
      day: "2-digit", month: "short", year: "numeric",
    });
  }

  function fmtDateShort(value) {
    const date = parseDate(value);
    if (!date) return "—";
    return date.toLocaleDateString("en-GB", {
      day: "2-digit", month: "short", year: "2-digit",
    });
  }

  function fmtMonth(value) {
    if (!value) return "—";
    const [year, month] = String(value).split("-").map(Number);
    const date = new Date(year, month - 1, 1);
    return date.toLocaleDateString("en-GB", { month: "short", year: "numeric" });
  }

  function clamp(value, min, max) {
    return Math.min(max, Math.max(min, value));
  }

  function escapeHtml(value) {
    return String(value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  /* ------------------------------- Colour -------------------------------- */
  function cssVar(name) {
    return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  }

  function withAlpha(color, alpha) {
    if (!color) return `rgba(148,163,184,${alpha})`;
    const value = String(color).trim();
    if (value.startsWith("#")) {
      let hex = value.slice(1);
      if (hex.length === 3) hex = hex.split("").map((c) => c + c).join("");
      const r = parseInt(hex.slice(0, 2), 16);
      const g = parseInt(hex.slice(2, 4), 16);
      const b = parseInt(hex.slice(4, 6), 16);
      return `rgba(${r},${g},${b},${alpha})`;
    }
    const rgb = value.match(/rgba?\(([^)]+)\)/);
    if (rgb) {
      const parts = rgb[1].split(",").map((part) => part.trim());
      return `rgba(${parts[0]},${parts[1]},${parts[2]},${alpha})`;
    }
    return value;
  }

  function hexToRgb(color) {
    const value = String(color).trim();
    if (!value.startsWith("#")) return { r: 148, g: 163, b: 184 };
    let hex = value.slice(1);
    if (hex.length === 3) hex = hex.split("").map((c) => c + c).join("");
    return {
      r: parseInt(hex.slice(0, 2), 16),
      g: parseInt(hex.slice(2, 4), 16),
      b: parseInt(hex.slice(4, 6), 16),
    };
  }

  function mixColor(from, to, amount) {
    const a = hexToRgb(from);
    const b = hexToRgb(to);
    const t = clamp(amount, 0, 1);
    const r = Math.round(a.r + (b.r - a.r) * t);
    const g = Math.round(a.g + (b.g - a.g) * t);
    const bValue = Math.round(a.b + (b.b - a.b) * t);
    return `rgb(${r},${g},${bValue})`;
  }

  /* --------------------------- Data & selection -------------------------- */
  function selectedCompanies() {
    if (!state.data) return [];
    if (state.company === "both") return state.data.meta.companies.slice();
    return [state.company];
  }

  function resolveCompany(preferred) {
    if (state.company !== "both") return state.company;
    return preferred;
  }

  function companyColor(symbol) {
    return symbol === "RELIANCE" ? cssVar("--rel") : cssVar("--ap");
  }

  function companyName(symbol) {
    return symbol === "RELIANCE" ? "RELIANCE" : "ASIANPAINT";
  }

  /* ------------------------------- Theme --------------------------------- */
  function applyTheme(theme) {
    const next = theme === "light" ? "light" : "dark";
    state.theme = next;
    document.documentElement.dataset.theme = next;
    try {
      localStorage.setItem("marketlens-theme", next);
    } catch (error) {
      /* Storage can be unavailable in private contexts. */
    }
    if (els.themeToggle) {
      els.themeToggle.setAttribute(
        "aria-label",
        next === "dark" ? "Switch to light theme" : "Switch to dark theme"
      );
      els.themeToggle.setAttribute("title", next === "dark" ? "Switch to light theme" : "Switch to dark theme");
    }
  }

  function initTheme() {
    let stored = null;
    try {
      stored = localStorage.getItem("marketlens-theme");
    } catch (error) {
      stored = null;
    }
    const preferred = stored || "dark";
    applyTheme(preferred);
  }

  function toggleTheme() {
    applyTheme(state.theme === "dark" ? "light" : "dark");
    refreshCurrentView();
  }

  /* ----------------------------- Company filter -------------------------- */
  function initCompanyFilter() {
    let stored = null;
    try {
      stored = localStorage.getItem("marketlens-company");
    } catch (error) {
      stored = null;
    }
    if (["both", "RELIANCE", "ASIANPAINT"].includes(stored)) {
      state.company = stored;
    }
    if (els.companyFilter) {
      els.companyFilter.value = state.company;
    }
    if (state.company !== "both") {
      state.maCompany = state.company;
      state.monthlyCompany = state.company;
      state.volumeCorrCompany = state.company;
    }
    updateFilterLabels();
    syncTabs();
  }

  function onCompanyChange(event) {
    const value = event.target.value;
    if (!["both", "RELIANCE", "ASIANPAINT"].includes(value)) return;
    state.company = value;
    if (value !== "both") {
      state.maCompany = value;
      state.monthlyCompany = value;
      state.volumeCorrCompany = value;
    }
    try {
      localStorage.setItem("marketlens-company", value);
    } catch (error) {
      /* Ignore unavailable storage. */
    }
    updateFilterLabels();
    syncTabs();
    refreshCurrentView();
  }

  function updateFilterLabels() {
    const longLabel = state.company === "both"
      ? "Showing both companies"
      : `Showing ${state.company}`;
    const shortLabel = state.company === "both" ? "Both companies" : state.company;
    [
      els.priceFilterStatus,
      els.returnsFilterStatus,
      els.riskFilterStatus,
    ].forEach((el) => {
      if (el) el.textContent = longLabel;
    });
    if (els.drawdownFilterStatus) {
      els.drawdownFilterStatus.textContent = shortLabel;
    }
  }

  /* ------------------------------- Tabs ---------------------------------- */
  function syncTabs() {
    const maCompany = resolveCompany(state.maCompany);
    const monthlyCompany = resolveCompany(state.monthlyCompany);
    const volumeCompany = resolveCompany(state.volumeCorrCompany);

    setTabGroupState(els.maTabs, maCompany);
    setTabGroupState(els.monthlyTabs, monthlyCompany);
    setTabGroupState(els.volumeCorrTabs, volumeCompany);
  }

  function setTabGroupState(group, activeCompany) {
    if (!group) return;
    const locked = state.company !== "both";
    group.classList.toggle("is-locked", locked);
    group.querySelectorAll(".tab").forEach((tab) => {
      const active = tab.dataset.company === activeCompany;
      tab.classList.toggle("is-active", active);
      tab.setAttribute("aria-selected", String(active));
      tab.classList.toggle("is-disabled", locked && !active);
      tab.setAttribute("aria-disabled", String(locked && !active));
      tab.title = locked && !active
        ? "Clear the company filter to switch this chart independently."
        : "";
    });
  }

  function bindTabs() {
    const groups = [
      [els.maTabs, "maCompany"],
      [els.monthlyTabs, "monthlyCompany"],
      [els.volumeCorrTabs, "volumeCorrCompany"],
    ];
    groups.forEach(([group, key]) => {
      if (!group) return;
      group.addEventListener("click", (event) => {
        const tab = event.target.closest(".tab");
        if (!tab || !group.contains(tab)) return;
        if (state.company !== "both") return;
        const company = tab.dataset.company;
        if (!["RELIANCE", "ASIANPAINT"].includes(company)) return;
        state[key] = company;
        syncTabs();
        refreshCurrentView();
      });
    });
  }

  /* ------------------------------ Navigation ------------------------------ */
  function viewFromHash() {
    const value = (window.location.hash || "").replace(/^#/, "").trim();
    return VIEWS.has(value) ? value : "overview";
  }

  function setView(view, options = {}) {
    const nextView = VIEWS.has(view) ? view : "overview";
    const shouldScroll = options.scroll !== false;
    state.currentView = nextView;

    if (window.MarketLensCharts && window.MarketLensCharts.destroyAll) {
      window.MarketLensCharts.destroyAll();
    }

    els.views.forEach((section) => {
      const active = section.dataset.view === nextView;
      section.classList.toggle("is-active", active);
      section.hidden = !active;
    });

    els.navLinks.forEach((link) => {
      const active = link.dataset.view === nextView;
      link.classList.toggle("is-active", active);
      if (active) {
        link.setAttribute("aria-current", "page");
      } else {
        link.removeAttribute("aria-current");
      }
    });

    closeSidebar();

    if (state.data && options.render !== false) {
      window.MarketLensDashboard?.render(nextView);
      window.requestAnimationFrame(() => {
        window.MarketLensCharts?.render(nextView);
      });
    }

    if (shouldScroll) {
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
  }

  function onHashChange() {
    setView(viewFromHash());
  }

  function refreshCurrentView() {
    if (!state.data) return;
    if (window.MarketLensCharts && window.MarketLensCharts.destroyAll) {
      window.MarketLensCharts.destroyAll();
    }
    window.MarketLensDashboard?.render(state.currentView);
    window.requestAnimationFrame(() => {
      window.MarketLensCharts?.render(state.currentView);
    });
  }

  /* ------------------------------- Sidebar -------------------------------- */
  function openSidebar() {
    if (!els.sidebar || !els.overlay) return;
    els.sidebar.classList.add("is-open");
    els.overlay.hidden = false;
    els.menuBtn?.setAttribute("aria-expanded", "true");
    document.body.style.overflow = "hidden";
  }

  function closeSidebar() {
    if (!els.sidebar || !els.overlay) return;
    if (!els.sidebar.classList.contains("is-open")) return;
    els.sidebar.classList.remove("is-open");
    els.overlay.hidden = true;
    els.menuBtn?.setAttribute("aria-expanded", "false");
    document.body.style.overflow = "";
  }

  function bindSidebar() {
    els.menuBtn?.addEventListener("click", openSidebar);
    els.sidebarClose?.addEventListener("click", closeSidebar);
    els.overlay?.addEventListener("click", closeSidebar);
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") closeSidebar();
    });
    els.navLinks.forEach((link) => link.addEventListener("click", closeSidebar));
  }

  /* -------------------------------- Copy --------------------------------- */
  function bindCopyButton() {
    const button = document.getElementById("copyRunCommand");
    if (!button) return;
    button.addEventListener("click", async () => {
      const command = 'cd "D:\\Data Analyst IBM"\npython -m http.server 8000';
      try {
        await navigator.clipboard.writeText(command);
        button.textContent = "Copied";
        window.setTimeout(() => { button.textContent = "Copy"; }, 1600);
      } catch (error) {
        button.textContent = "Select manually";
        window.setTimeout(() => { button.textContent = "Copy"; }, 1800);
      }
    });
  }

  /* ----------------------------- Data loading ----------------------------- */
  function showDataError(error) {
    console.error("MarketLens data load failed:", error);
    if (!els.main) return;
    const banner = document.createElement("div");
    banner.className = "callout callout-warning";
    banner.setAttribute("role", "alert");
    banner.innerHTML = `
      <svg aria-hidden="true"><use href="#i-warning"></use></svg>
      <p><strong>Dashboard data could not be loaded.</strong> The browser blocks local JSON requests when this page is opened as a file. Run a local server from the project root with <code>python -m http.server 8000</code>, then open <code>http://localhost:8000/frontend/</code>.</p>
    `;
    els.main.prepend(banner);
  }

  async function loadData() {
    const response = await fetch("data/stock_data.json", { cache: "no-store" });
    if (!response.ok) {
      throw new Error(`HTTP ${response.status} while loading stock_data.json`);
    }
    const payload = await response.json();
    if (!payload || !payload.meta || !payload.companies || !payload.series) {
      throw new Error("stock_data.json does not contain the expected dashboard payload");
    }
    state.data = payload;
    state.ready = true;
  }

  /* --------------------------------- Boot --------------------------------- */
  async function boot() {
    cacheElements();
    initTheme();
    initCompanyFilter();
    bindSidebar();
    bindTabs();
    bindCopyButton();
    els.themeToggle?.addEventListener("click", toggleTheme);
    els.companyFilter?.addEventListener("change", onCompanyChange);
    window.addEventListener("hashchange", onHashChange);
    window.addEventListener("resize", () => {
      window.MarketLensCharts?.resizeAll?.();
    });

    try {
      await loadData();
      renderDatasetLabels();
      setView(viewFromHash(), { scroll: false });
    } catch (error) {
      showDataError(error);
      setView(viewFromHash(), { scroll: false, render: false });
    }
  }

  function renderDatasetLabels() {
    if (!state.data) return;
    const meta = state.data.meta;
    const values = {
      records: fmtInt(meta.records),
      companies: fmtInt(meta.companies.length),
      relianceRecords: fmtInt(state.data.companies.RELIANCE?.records),
      asianpaintRecords: fmtInt(state.data.companies.ASIANPAINT?.records),
      correlation: Number(state.data.correlation.dailyReturn).toFixed(4),
      period: meta.periodLabel,
    };
    Object.entries(values).forEach(([key, value]) => {
      document.querySelectorAll(`[data-kpi="${key}"]`).forEach((el) => {
        el.textContent = value;
      });
    });

    const liquidity = state.data.companies.RELIANCE.metrics.volumeMean / state.data.companies.ASIANPAINT.metrics.volumeMean;
    document.querySelectorAll("[data-headline]").forEach((el) => {
      if (el.dataset.headline === "liquidity") {
        el.textContent = `RELIANCE traded ~${liquidity.toFixed(1)}× ASIANPAINT's average daily volume.`;
      }
      if (el.dataset.headline === "volatility") {
        el.textContent = "RELIANCE remained more volatile after suspected breaks were isolated.";
      }
      if (el.dataset.headline === "returns") {
        el.textContent = "ASIANPAINT shows the stronger comparable annual price return.";
      }
    });
  }

  /* -------------------------------- Expose -------------------------------- */
  window.MarketLens = {
    state,
    VIEWS,
    els,
    selectedCompanies,
    resolveCompany,
    companyColor,
    companyName,
    cssVar,
    withAlpha,
    mixColor,
    clamp,
    fmtNum,
    fmtInt,
    fmtCurrency,
    fmtPct,
    fmtSignedPct,
    fmtCompact,
    fmtVolume,
    fmtDate,
    fmtDateShort,
    fmtMonth,
    escapeHtml,
    applyTheme,
    refreshCurrentView,
    setView,
    syncTabs,
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
