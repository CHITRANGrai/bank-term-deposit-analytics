const state = { year: "All", job: "All", contact: "All", education: "All", poutcome: "All", cross: null, search: "", sortKey: "contact_id", sortDir: 1 };
let rows = [];
let insights = {};

function theme() {
  const saved = localStorage.getItem("bank-theme") || "light";
  document.documentElement.setAttribute("data-theme", saved);
  const button = document.getElementById("theme");
  if (button) button.textContent = saved === "dark" ? "Light mode" : "Dark mode";
}

function fillSelect(id, values) {
  const el = document.getElementById(id);
  if (!el) return;
  el.innerHTML = ["All", ...values].map((value) => `<option value="${value}">${value}</option>`).join("");
  el.value = state[id] || "All";
}

function filtered() {
  return rows.filter((row) => {
    if (state.year !== "All" && String(row.campaign_year) !== String(state.year)) return false;
    if (state.job !== "All" && row.job !== state.job) return false;
    if (state.contact !== "All" && row.contact !== state.contact) return false;
    if (state.education !== "All" && row.education !== state.education) return false;
    if (state.poutcome !== "All" && row.poutcome !== state.poutcome) return false;
    if (state.cross && row[state.cross.field] !== state.cross.value) return false;
    if (state.search) {
      const hay = `${row.job} ${row.education} ${row.month} ${row.contact} ${row.poutcome}`.toLowerCase();
      if (!hay.includes(state.search)) return false;
    }
    return true;
  });
}

function conversion(list) {
  if (!list.length) return 0;
  return list.reduce((sum, row) => sum + row.subscribed, 0) / list.length;
}

function yearSlice(year) {
  return rows.filter((row) => {
    if (row.campaign_year !== year) return false;
    if (state.job !== "All" && row.job !== state.job) return false;
    if (state.contact !== "All" && row.contact !== state.contact) return false;
    if (state.education !== "All" && row.education !== state.education) return false;
    if (state.poutcome !== "All" && row.poutcome !== state.poutcome) return false;
    if (state.cross && row[state.cross.field] !== state.cross.value) return false;
    return true;
  });
}

function pct(value) {
  return `${(value * 100).toFixed(1)}%`;
}

function deltaText(current, previous, label, mode) {
  if (!previous.length || !current.length) return { text: `${label}: no comparison`, down: false };
  if (mode === "count") {
    const change = (current.length - previous.length) / previous.length;
    const sign = change >= 0 ? "+" : "";
    return { text: `${label} ${sign}${(change * 100).toFixed(1)}%`, down: change < 0 };
  }
  if (mode === "subs") {
    const now = current.reduce((sum, row) => sum + row.subscribed, 0);
    const before = previous.reduce((sum, row) => sum + row.subscribed, 0);
    const change = before ? (now - before) / before : 0;
    const sign = change >= 0 ? "+" : "";
    return { text: `${label} ${sign}${(change * 100).toFixed(1)}%`, down: change < 0 };
  }
  const change = conversion(current) - conversion(previous);
  const sign = change >= 0 ? "+" : "";
  return { text: `${label} ${sign}${(change * 100).toFixed(1)} pts`, down: change < 0 };
}

function renderKpis(list) {
  const host = document.getElementById("kpis");
  if (!host) return;
  const years = [...new Set(list.map((row) => row.campaign_year))].sort();
  const latest = years[years.length - 1];
  const prior = latest ? latest - 1 : null;
  const currentYear = latest ? yearSlice(latest) : [];
  const priorYear = prior ? yearSlice(prior) : [];
  const subs = list.reduce((sum, row) => sum + row.subscribed, 0);
  const cellular = list.filter((row) => row.contact === "cellular");
  const items = [
    ["Contacts", list.length.toLocaleString(), deltaText(currentYear, priorYear, `${latest} vs ${prior}`, "count")],
    ["Subscriptions", subs.toLocaleString(), deltaText(currentYear, priorYear, `${latest} vs ${prior}`, "subs")],
    ["Conversion", pct(conversion(list)), deltaText(currentYear, priorYear, `${latest} vs ${prior}`, "rate")],
    ["Cellular conversion", pct(conversion(cellular)), { text: list.some((row) => row.contact === "telephone") ? `Telephone ${pct(conversion(list.filter((row) => row.contact === "telephone")))}` : "No telephone contacts in this view", down: false }],
  ];
  host.innerHTML = items.map(([label, value, delta]) => `
    <article class="card kpi">
      <div class="label">${label}</div>
      <div class="value">${value}</div>
      <div class="delta ${delta.down ? "down" : ""}">${delta.text}</div>
    </article>`).join("");
}

function groupRate(list, field) {
  const map = new Map();
  list.forEach((row) => {
    const key = row[field];
    const item = map.get(key) || { contacts: 0, subs: 0 };
    item.contacts += 1;
    item.subs += row.subscribed;
    map.set(key, item);
  });
  return [...map.entries()]
    .map(([key, item]) => ({ key, contacts: item.contacts, rate: item.subs / item.contacts }))
    .sort((a, b) => b.rate - a.rate);
}

function plot(id, data, layout) {
  const node = document.getElementById(id);
  if (!node || !window.Plotly) return;
  const dark = document.documentElement.getAttribute("data-theme") === "dark";
  Plotly.react(node, data, {
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    font: { color: dark ? "#e7eee9" : "#14221c", family: "Segoe UI" },
    margin: { t: 36, r: 16, b: 64, l: 48 },
    ...layout,
  }, { displayModeBar: false, responsive: true });
  if (!node.dataset.bound) {
    node.dataset.bound = "1";
    node.on("plotly_click", (event) => {
      const point = event.points && event.points[0];
      if (!point) return;
      const field = node.dataset.field;
      const value = point.x !== undefined && node.dataset.axis === "x" ? point.x : point.y;
      toggleCross(field, String(value));
    });
  }
}

function toggleCross(field, value) {
  if (state.cross && state.cross.field === field && state.cross.value === value) state.cross = null;
  else state.cross = { field, value };
  render();
}

function renderCharts(list) {
  const jobs = groupRate(list, "job");
  const jobNode = document.getElementById("jobChart");
  if (jobNode) {
    jobNode.dataset.field = "job";
    jobNode.dataset.axis = "y";
    plot("jobChart", [{
      type: "bar",
      orientation: "h",
      y: jobs.map((item) => item.key).reverse(),
      x: jobs.map((item) => item.rate).reverse(),
      marker: { color: "#0F6E56" },
      hovertemplate: "%{y}<br>Conversion %{x:.1%}<extra></extra>",
    }], { title: "Conversion by job", xaxis: { tickformat: ".0%" } });
  }
  const months = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"];
  const monthRates = groupRate(list, "month").sort((a, b) => months.indexOf(a.key) - months.indexOf(b.key));
  const monthNode = document.getElementById("monthChart");
  if (monthNode) {
    monthNode.dataset.field = "month";
    monthNode.dataset.axis = "x";
    plot("monthChart", [{
      type: "bar",
      x: monthRates.map((item) => item.key),
      y: monthRates.map((item) => item.rate),
      marker: { color: "#B45309" },
      hovertemplate: "%{x}<br>Conversion %{y:.1%}<br>Contacts %{customdata}<extra></extra>",
      customdata: monthRates.map((item) => item.contacts),
    }], { title: "Conversion by month", yaxis: { tickformat: ".0%" } });
  }
  const contacts = groupRate(list, "contact");
  const contactNode = document.getElementById("contactChart");
  if (contactNode) {
    contactNode.dataset.field = "contact";
    contactNode.dataset.axis = "x";
    plot("contactChart", [{
      type: "bar",
      x: contacts.map((item) => item.key),
      y: contacts.map((item) => item.rate),
      marker: { color: "#1D4E89" },
      hovertemplate: "%{x}<br>Conversion %{y:.1%}<extra></extra>",
    }], { title: "Conversion by contact channel", yaxis: { tickformat: ".0%" } });
  }
  [["eduChart", "education"], ["maritalChart", "marital"], ["outcomeChart", "poutcome"]].forEach(([id, field]) => {
    const node = document.getElementById(id);
    if (!node) return;
    const grouped = groupRate(list, field);
    node.dataset.field = field;
    node.dataset.axis = "x";
    plot(id, [{
      type: "bar",
      x: grouped.map((item) => item.key),
      y: grouped.map((item) => item.rate),
      marker: { color: "#0F6E56" },
      hovertemplate: "%{x}<br>Conversion %{y:.1%}<br>Contacts %{customdata}<extra></extra>",
      customdata: grouped.map((item) => item.contacts),
    }], { title: `Conversion by ${field}`, yaxis: { tickformat: ".0%" } });
  });
  const ageNode = document.getElementById("ageChart");
  if (ageNode) {
    const bands = ["<30", "30-39", "40-49", "50-59", "60+"];
    const bandOf = (age) => (age < 30 ? "<30" : age < 40 ? "30-39" : age < 50 ? "40-49" : age < 60 ? "50-59" : "60+");
    const grouped = bands.map((band) => {
      const slice = list.filter((row) => bandOf(row.age) === band);
      return { key: band, rate: conversion(slice), contacts: slice.length };
    });
    plot("ageChart", [{
      type: "bar",
      x: grouped.map((item) => item.key),
      y: grouped.map((item) => item.rate),
      marker: { color: "#7C3AED" },
      hovertemplate: "%{x}<br>Conversion %{y:.1%}<br>Contacts %{customdata}<extra></extra>",
      customdata: grouped.map((item) => item.contacts),
    }], { title: "Conversion by age band", yaxis: { tickformat: ".0%" } });
  }
}

function renderInsights() {
  const host = document.getElementById("insights");
  if (!host) return;
  host.innerHTML = `
    <h2>Key insights</h2>
    <p>Across ${insights.rows.toLocaleString()} contacts, ${insights.subscriptions.toLocaleString()} clients subscribed. Conversion is ${pct(insights.conversion)}.</p>
    <p>Cellular contacts converted at ${pct(insights.cellular_conversion)}. Telephone contacts converted at ${pct(insights.telephone_conversion)}.</p>
    <p>Clients whose previous campaign succeeded converted at ${pct(insights.prior_success_conversion)}. Students converted at ${pct(insights.student_conversion)} and retired clients at ${pct(insights.retired_conversion)}. Blue-collar clients converted at ${pct(insights.blue_collar_conversion)}.</p>
    <p>A logistic model that excludes call duration, because duration is unknown before the call, reached a holdout ROC-AUC of ${insights.model_auc_no_duration.toFixed(2)}.</p>`;
}

function renderTable(list) {
  const body = document.getElementById("rows");
  if (!body) return;
  const sorted = [...list].sort((a, b) => {
    const av = a[state.sortKey];
    const bv = b[state.sortKey];
    if (av < bv) return -1 * state.sortDir;
    if (av > bv) return 1 * state.sortDir;
    return 0;
  });
  const page = sorted.slice(0, 250);
  body.innerHTML = page.map((row) => `<tr>
    <td>${row.contact_id}</td><td>${row.age}</td><td>${row.job}</td><td>${row.education}</td>
    <td>${row.contact}</td><td>${row.month}</td><td>${row.campaign_year}</td><td>${row.duration}</td>
    <td>${row.poutcome}</td><td>${row.subscribed ? "yes" : "no"}</td>
  </tr>`).join("");
  const count = document.getElementById("count");
  if (count) count.textContent = `${list.length.toLocaleString()} contacts. Showing the first ${page.length}.`;
}

function exportCsv() {
  const list = filtered();
  const header = ["contact_id", "age", "job", "education", "contact", "month", "campaign_year", "duration", "poutcome", "subscribed"];
  const lines = [header.join(",")].concat(list.map((row) => header.map((key) => row[key]).join(",")));
  const blob = new Blob([lines.join("\n")], { type: "text/csv" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = "filtered-contacts.csv";
  link.click();
}

function render() {
  const list = filtered();
  const chip = document.getElementById("chip");
  if (chip) {
    if (state.cross) {
      chip.hidden = false;
      chip.textContent = `Filtered by ${state.cross.value}. Click it again to clear.`;
      chip.onclick = () => { state.cross = null; render(); };
    } else {
      chip.hidden = true;
    }
  }
  renderKpis(list);
  renderCharts(list);
  renderInsights();
  renderTable(list);
}

function bindFilters() {
  ["year", "job", "contact", "education", "poutcome"].forEach((id) => {
    const el = document.getElementById(id);
    if (!el) return;
    el.addEventListener("change", () => {
      state[id] = el.value;
      render();
    });
  });
  const search = document.getElementById("search");
  if (search) search.addEventListener("input", () => { state.search = search.value.trim().toLowerCase(); render(); });
  const exportButton = document.getElementById("export");
  if (exportButton) exportButton.addEventListener("click", exportCsv);
  document.querySelectorAll("th[data-key]").forEach((th) => {
    th.addEventListener("click", () => {
      const key = th.dataset.key;
      if (state.sortKey === key) state.sortDir *= -1;
      else { state.sortKey = key; state.sortDir = 1; }
      render();
    });
  });
  const themeButton = document.getElementById("theme");
  if (themeButton) themeButton.addEventListener("click", () => {
    const next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
    localStorage.setItem("bank-theme", next);
    theme();
    render();
  });
}

async function boot() {
  theme();
  const response = await fetch("data/contacts.json");
  const payload = await response.json();
  rows = payload.rows;
  insights = payload.insights;
  fillSelect("year", [...new Set(rows.map((row) => row.campaign_year))].sort());
  fillSelect("job", [...new Set(rows.map((row) => row.job))].sort());
  fillSelect("contact", [...new Set(rows.map((row) => row.contact))].sort());
  fillSelect("education", [...new Set(rows.map((row) => row.education))].sort());
  fillSelect("poutcome", [...new Set(rows.map((row) => row.poutcome))].sort());
  bindFilters();
  document.getElementById("loading").hidden = true;
  document.getElementById("app").hidden = false;
  render();
}

boot();
