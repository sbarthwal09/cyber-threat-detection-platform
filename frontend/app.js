"use strict";

const element = (id) => document.getElementById(id);
const formatNumber = new Intl.NumberFormat();
const formatClock = new Intl.DateTimeFormat(undefined, { hour: "2-digit", minute: "2-digit" });
const percentage = (value) => (100 * value).toFixed(1) + "%";
const notice = element("notice");
const startButton = element("start-replay");
const stopButton = element("stop-replay");
const filterForm = element("filters");
let appliedFilters = "";
let alertRequest = 0;
let replayReady = false;
let categoryChart;
let timeChart;

async function api(path, options = {}) {
  const response = await fetch(path, options);
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    const detail = typeof body.detail === "string" ? body.detail : `Request failed (${response.status}).`;
    throw new Error(detail);
  }
  return response.json();
}

function showNotice(message) {
  notice.textContent = message;
  notice.hidden = !message;
}

function showView() {
  const uploading = location.hash === "#upload";
  element("overview").hidden = uploading;
  element("upload").hidden = !uploading;
  const current = element(uploading ? "upload-link" : "overview-link");
  const other = element(uploading ? "overview-link" : "upload-link");
  current.setAttribute("aria-current", "page");
  other.removeAttribute("aria-current");
  if (!uploading) {
    categoryChart?.resize();
    timeChart?.resize();
  }
}

function createCharts() {
  Chart.defaults.color = "#52637a";
  Chart.defaults.font.family = "system-ui, sans-serif";
  const grid = { color: "#e8edf3" };
  const sharedOptions = { responsive: true, maintainAspectRatio: false, animation: false,
    plugins: { legend: { display: false } } };
  categoryChart = new Chart(element("category-chart"), {
    type: "bar",
    data: { labels: [], datasets: [{ data: [], backgroundColor: ["#0b6d65", "#308b82", "#407db1", "#7064a6"],
      borderRadius: 5, maxBarThickness: 21 }] },
    options: { ...sharedOptions, indexAxis: "y", scales: {
      x: { beginAtZero: true, suggestedMax: 3, ticks: { precision: 0 }, grid },
      y: { grid: { display: false } }
    } }
  });
  timeChart = new Chart(element("time-chart"), {
    type: "line",
    data: { labels: [], datasets: [{ data: [], borderColor: "#16776c", backgroundColor: "#d7ede8",
      pointRadius: 2.5, pointHoverRadius: 5, tension: .24, fill: true }] },
    options: { ...sharedOptions, scales: {
      x: { ticks: { maxTicksLimit: 5, maxRotation: 0 }, grid: { display: false } },
      y: { beginAtZero: true, suggestedMax: 3, ticks: { precision: 0 }, grid }
    } }
  });
}

function updateChart(chart, labels, values) {
  chart.data.labels = labels;
  chart.data.datasets[0].data = values;
  chart.update();
}

function renderStats(stats) {
  for (const key of ["total", "normal", "attacks"]) {
    element(`stat-${key}`).textContent = formatNumber.format(stats[key]);
  }
  element("stat-high").textContent = formatNumber.format(stats.severity.High);
  for (const level of ["Low", "Medium", "High"]) {
    element(`severity-${level.toLowerCase()}`).textContent = stats.severity[level];
  }
  const categories = Object.entries(stats.attack_categories);
  updateChart(categoryChart, categories.map(([key]) => key), categories.map(([, value]) => value));
  element("category-chart").setAttribute("aria-label",
    categories.map(([key, value]) => `${key}: ${value}`).join(", "));
  const minutes = stats.alerts_over_time.map((bin) => formatClock.format(new Date(bin.minute)));
  const counts = stats.alerts_over_time.map((bin) => bin.count);
  updateChart(timeChart, minutes, counts);
  element("time-chart").setAttribute("aria-label",
    "Alerts per minute. " + minutes.map((minute, index) => `${minute}: ${counts[index]}`).join(", "));
}

function addCells(table, values) {
  const row = table.insertRow();
  for (const value of values) {
    const cell = row.insertCell();
    if (value instanceof HTMLElement) {
      cell.append(value);
    } else {
      cell.textContent = value;
    }
  }
}

async function refreshAlerts() {
  const request = ++alertRequest;
  const alerts = await api(`/api/alerts${appliedFilters}`);
  if (request !== alertRequest) return;
  const table = element("alerts-body");
  table.replaceChildren();
  for (const alert of alerts) {
    const severity = document.createElement("span");
    severity.className = `pill ${alert.severity.toLowerCase()}`;
    severity.textContent = alert.severity;
    addCells(table, [new Date(alert.created_at).toLocaleString(), severity, alert.category,
      alert.source === "replay" ? "Replay" : "CSV upload", percentage(alert.confidence)]);
  }
  const empty = element("alerts-empty");
  empty.hidden = alerts.length > 0;
  empty.textContent = appliedFilters ? "No alerts match these filters." :
    "No alerts yet. Start the replay or upload a CSV.";
}

function renderReplay(status) {
  const running = status.phase === "running";
  startButton.disabled = running || !replayReady;
  stopButton.disabled = !running;
  const progress = `${status.processed} of ${status.total} records analyzed.`;
  const text = {
    idle: "Analyzes one stored record every 1.5 seconds.",
    running: `Running · ${progress}`,
    stopped: `Stopped · ${progress}`,
    completed: `Complete · ${progress}`,
    error: "Replay stopped after an error. Check the terminal log."
  };
  const statusLine = element("replay-status");
  if (statusLine.textContent !== text[status.phase]) statusLine.textContent = text[status.phase];
}

async function refreshDashboard() {
  const [stats, replay] = await Promise.all([api("/api/stats"), api("/api/replay")]);
  renderStats(stats);
  renderReplay(replay);
  await refreshAlerts();
}

async function replayAction(action) {
  startButton.disabled = true;
  stopButton.disabled = true;
  showNotice("");
  try {
    const options = { method: "POST" };
    if (action === "start") {
      options.headers = { "Content-Type": "application/json" };
      options.body = JSON.stringify({ count: 24 });
    }
    renderReplay(await api(`/api/replay/${action}`, options));
    await refreshDashboard();
  } catch (error) {
    showNotice(error.message);
    const status = await api("/api/replay").catch(() => null);
    if (status) renderReplay(status);
  }
}

filterForm.addEventListener("submit", (event) => {
  event.preventDefault();
  const filters = new URLSearchParams();
  const form = new FormData(filterForm);
  for (const field of ["severity", "category", "since", "until"]) {
    const value = form.get(field);
    if (value) {
      filters.set(field, field === "since" || field === "until" ? new Date(value).toISOString() : value);
    }
  }
  if (filters.has("since") && filters.has("until") && filters.get("since") > filters.get("until")) {
    showNotice("Choose an end time after the start time.");
    return;
  }
  showNotice("");
  appliedFilters = filters.size ? `?${filters}` : "";
  refreshAlerts().catch((error) => showNotice(error.message));
});

filterForm.addEventListener("reset", () => {
  appliedFilters = "";
  showNotice("");
  refreshAlerts().catch((error) => showNotice(error.message));
});

element("upload-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = element("submit-upload");
  const status = element("upload-status");
  const results = element("upload-results");
  button.disabled = true;
  status.classList.remove("error");
  status.textContent = "Analyzing records…";
  results.hidden = true;
  try {
    const outcome = await api("/api/predict/csv", { method: "POST", body: new FormData(event.currentTarget) });
    const table = element("results-body");
    table.replaceChildren();
    outcome.predictions.forEach((record, index) => {
      addCells(table, [index + 1, record.prediction, record.category,
        percentage(record.confidence), percentage(record.category_score)]);
    });
    status.textContent = `${formatNumber.format(outcome.count)} records analyzed.`;
    results.hidden = false;
    refreshDashboard().catch((error) => showNotice(error.message));
  } catch (error) {
    status.classList.add("error");
    status.textContent = error.message;
  } finally {
    button.disabled = false;
  }
});

async function initialize() {
  createCharts();
  showView();
  const health = await api("/api/health");
  replayReady = health.replay_ready;
  const status = element("model-status");
  status.textContent = health.model_ready ? "Models ready" : "Setup required";
  status.classList.toggle("ready", health.model_ready);
  if (!health.model_ready) {
    showNotice("Train the models with python -m ml.train, then restart the server.");
  } else if (!replayReady) {
    showNotice("Download KDDTest+.txt and restart the server to enable replay.");
  }
  await refreshDashboard();
  // Schedule the next refresh only after this one completes.
  async function poll() {
    try {
      await refreshDashboard();
    } catch (error) {
      showNotice(error.message);
    } finally {
      setTimeout(poll, 1000);
    }
  }
  setTimeout(poll, 1000);
}

window.addEventListener("hashchange", showView);
startButton.addEventListener("click", () => replayAction("start"));
stopButton.addEventListener("click", () => replayAction("stop"));
initialize().catch((error) => showNotice(error.message));
