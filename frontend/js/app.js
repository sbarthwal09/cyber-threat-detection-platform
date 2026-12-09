/** Route between views, poll live data, and coordinate dashboard actions. */
import { initAlerts, paintFeed, refreshAlerts, restoreAlertView } from "./alerts.js";
import { paintCharts, restyleCharts } from "./charts.js";
import { showAbout, showPerformance } from "./reports.js";
import { addRow, api, el, node, number, percent, post, reduceMotion, setNotice, toast } from "./ui.js";

const routes = new Map([...document.querySelectorAll("nav [data-view]")]
  .map((link) => [link.dataset.view, link.textContent.trim().split(" ").slice(1).join(" ")]));
const phaseLabel = { idle: "Ready", running: "Running", paused: "Paused", stopped: "Stopped", completed: "Complete", error: "Replay error" };
const counter = new Map();
let view = "overview";
let uiConfig;
let health;
let stats;
let replay;
let refreshId = 0;
let replayBusy = false;
let lastResults = null;

function selectView(moveFocus = false) {
  const [hash, parameters] = location.hash.slice(1).split("?");
  view = routes.has(hash) ? hash : "overview";
  for (const section of document.querySelectorAll(".view")) section.hidden = section.id !== view;
  for (const link of document.querySelectorAll("nav [data-view]")) {
    if (link.dataset.view === view) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  el("current-view").textContent = routes.get(view);
  if (moveFocus) {
    el(view + "-title").focus({ preventScroll: true });
    window.scrollTo(0, 0);
  }
  if (view === "alerts") {
    restoreAlertView(new URLSearchParams(parameters));
    refreshAlerts();
  }
  if (view === "performance") showPerformance();
  if (view === "about") showAbout();
  if (view === "overview") {
    paintCharts(stats);
    if (uiConfig) refresh();
  }
}

function setTheme(name) {
  document.documentElement.dataset.theme = name;
  const light = name === "light";
  el("theme-toggle").textContent = light ? "Dark mode" : "Light mode";
  el("theme-toggle").setAttribute("aria-pressed", String(light));
  const themeColor = document.querySelector('meta[name="theme-color"]');
  if (themeColor) themeColor.content = light ? "#f2f5fa" : "#0b111b";
  restyleCharts(stats);
}

function animateCounter(key, target, format = number) {
  const item = el("stat-" + key);
  item.classList.remove("skeleton");
  const last = counter.get(key);
  if (last?.target === target) return;
  if (last) cancelAnimationFrame(last.frame);
  if (target == null) {
    item.textContent = "—";
    counter.delete(key);
    return;
  }
  const initial = last?.current ?? 0;
  const next = { target, current: initial };
  counter.set(key, next);
  const start = performance.now();
  function tick(now) {
    const time = reduceMotion() ? 1 : Math.min((now - start) / 320, 1);
    next.current = initial + (target - initial) * (1 - (1 - time) ** 3);
    item.textContent = format(next.current);
    if (time < 1) next.frame = requestAnimationFrame(tick);
  }
  next.frame = requestAnimationFrame(tick);
}

function paintStats(current) {
  el("stats").setAttribute("aria-busy", "false");
  for (const key of ["total", "normal", "attacks"]) animateCounter(key, current[key], (value) => number(Math.round(value)));
  animateCounter("high", current.severity.High, (value) => number(Math.round(value)));
  animateCounter("rate", current.total ? current.attacks / current.total : null, percent);
  paintCharts(current);
}

function paintReplay(status) {
  replay = status;
  const { phase, processed, total } = status;
  const running = phase === "running";
  const paused = phase === "paused";
  const available = Boolean(health?.replay_ready);
  const progressBar = el("replay-progress");
  progressBar.max = total || 1;
  progressBar.value = processed;
  const progress = total ? ` · ${number(processed)} of ${number(total)} analysed` : "";
  const label = !available ? "Replay requires the NSL-KDD test file." : phaseLabel[phase] + progress;
  if (el("replay-status").textContent !== label) el("replay-status").textContent = label;
  el("start-replay").textContent = paused ? "Resume" : "Start";
  el("start-replay").disabled = replayBusy || !available || running;
  el("pause-replay").disabled = replayBusy || !running;
  el("stop-replay").disabled = replayBusy || !(running || paused);
  el("reset-replay").disabled = replayBusy || phase === "idle";
  el("replay-speed").disabled = replayBusy || !available;
  el("replay-count").disabled = replayBusy || !available;
}

function connectionError(message) {
  el("connection-error").hidden = !message;
  el("connection-message").textContent = message;
  const indicator = el("model-status");
  indicator.classList.toggle("offline", Boolean(message));
  indicator.classList.toggle("ready", !message && Boolean(health?.model_ready));
  indicator.textContent = message ? "Disconnected" : health?.model_ready ? "Models ready" : "Setup required";
  if (message) el("last-updated").textContent = "Live updates paused";
}

async function refresh() {
  const id = ++refreshId;
  try {
    const [latest, currentReplay, feed] = await Promise.all([
      api("/api/stats"), api("/api/replay"),
      view === "overview" ? api("/api/alerts?limit=6") : Promise.resolve(null),
    ]);
    if (id !== refreshId) return;
    const changed = latest.total !== stats?.total || latest.attacks !== stats?.attacks;
    stats = latest;
    paintStats(latest);
    paintReplay(currentReplay);
    if (feed) paintFeed(feed);
    if (changed && view === "alerts") refreshAlerts();
    connectionError("");
    el("last-updated").textContent = "Updated " + new Date().toLocaleTimeString(
      [], { hour: "2-digit", minute: "2-digit", second: "2-digit" },
    );
  } catch (error) {
    if (id === refreshId) connectionError(`Live updates are unavailable. ${error.message}`);
  }
}

async function loadSettings() {
  try {
    const [settings, readiness] = await Promise.all([api("/api/ui"), api("/api/health")]);
    uiConfig = settings;
    health = readiness;
    const speed = el("replay-speed");
    const selected = speed.value || String(settings.replay_speeds[0]);
    const options = settings.replay_speeds.map((value) => {
      const option = node("option", value + "×");
      option.value = value;
      return option;
    });
    speed.replaceChildren(...options);
    speed.value = selected;
    const count = el("replay-count");
    const selectedCount = count.value || String(settings.replay_count);
    const countOptions = settings.replay_counts.map((value) => {
      const option = node("option", value + " rows");
      option.value = value;
      return option;
    });
    count.replaceChildren(...countOptions);
    count.value = settings.replay_counts.map(String).includes(selectedCount)
      ? selectedCount : String(settings.replay_count);
    el("clear-data").disabled = settings.reset_mode === "disabled";
    el("reset-help").hidden = settings.reset_mode !== "disabled";
    el("upload-help").textContent = `Use the NSL-KDD headers from the demo file. Up to ${number(settings.upload_rows)} records and ${number(settings.upload_bytes / 1024 ** 2)} MiB per CSV.`;
    el("submit-upload").disabled = !health.model_ready;
    setNotice("service-note", !health.model_ready ? "The model bundle is missing. Check MODEL_PATH and restart the server." :
      health.replay_ready ? "" : "CSV prediction is ready. Mount the NSL-KDD test file to enable replay.");
    await refresh();
  } catch (error) {
    connectionError(`The dashboard could not connect. ${error.message}`);
  }
}

async function replayAction(action) {
  if (replayBusy) return;
  replayBusy = true;
  refreshId += 1;
  if (replay) paintReplay(replay);
  try {
    const speed = Number(el("replay-speed").value);
    const count = Number(el("replay-count").value) || uiConfig.replay_count;
    const body = action === "start" ? { count, speed } :
      action === "speed" ? { speed } : undefined;
    const response = await post("/api/replay/" + action, body);
    if (action !== "speed") paintReplay(response);
    const notices = { pause: "Replay paused.", stop: "Replay stopped.", reset: "Replay progress reset." };
    if (notices[action]) toast(notices[action]);
  } catch (error) {
    toast(error.message, "error");
  } finally {
    replayBusy = false;
    if (replay) paintReplay(replay);
    await refresh();
  }
}

function downloadResults() {
  if (!lastResults) return;
  const header = ["row", "prediction", "category", "confidence", "attack_score", "category_score"];
  const lines = [header.join(",")];
  lastResults.forEach((record, index) => {
    lines.push([index + 1, record.prediction, record.category, record.confidence,
      record.attack_score, record.category_score].join(","));
  });
  const url = URL.createObjectURL(new Blob([lines.join("\n")], { type: "text/csv" }));
  const link = node("a");
  link.href = url;
  link.download = "predictions.csv";
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function initUpload() {
  const form = el("upload-form");
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const button = el("submit-upload");
    const status = el("upload-status");
    button.disabled = true;
    status.classList.remove("error");
    status.textContent = "Analysing connections…";
    el("upload-results").hidden = true;
    el("upload-summary").hidden = true;
    el("download-results").disabled = true;
    lastResults = null;
    try {
      const outcome = await api("/api/predict/csv", { method: "POST", body: new FormData(form) });
      const table = el("results-body");
      table.replaceChildren();
      outcome.predictions.forEach((record, index) => addRow(table, [number(index + 1), record.prediction,
        record.category, percent(record.confidence), percent(record.category_score)]));
      lastResults = outcome.predictions;
      const attacks = lastResults.filter((record) => record.prediction === "Attack").length;
      el("upload-summary").textContent = `${number(attacks)} attacks · ${number(lastResults.length - attacks)} normal · ${number(outcome.count)} records analysed.`;
      el("upload-summary").hidden = false;
      status.textContent = `${number(outcome.count)} records analysed.`;
      el("download-results").disabled = false;
      el("upload-results").hidden = false;
      toast("CSV analysis complete.");
      await refresh();
    } catch (error) {
      status.classList.add("error");
      status.textContent = error.message;
      toast(error.message, "error");
    } finally {
      button.disabled = !health?.model_ready;
    }
  });
  el("download-results").addEventListener("click", downloadResults);
}

function initClear() {
  const dialog = el("clear-dialog");
  const form = el("clear-form");
  el("clear-data").addEventListener("click", () => {
    form.reset();
    setNotice("clear-error", "");
    el("password-field").hidden = uiConfig.reset_mode !== "password";
    dialog.showModal();
  });
  el("cancel-clear").addEventListener("click", () => dialog.close());
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    el("confirm-clear").disabled = true;
    el("cancel-clear").disabled = true;
    setNotice("clear-error", "");
    try {
      const result = await post("/api/data/clear", { confirm: true, password: new FormData(form).get("password") });
      dialog.close();
      form.reset();
      toast(`Cleared ${number(result.predictions)} predictions and ${number(result.alerts)} alerts.`);
      el("upload-results").hidden = true;
      el("upload-summary").hidden = true;
      el("download-results").disabled = true;
      el("upload-status").textContent = "";
      lastResults = null;
      paintFeed([]);
      await refresh();
      if (view === "alerts") await refreshAlerts();
    } catch (error) {
      if (dialog.open) setNotice("clear-error", error.message);
      else toast(error.message, "error");
    } finally {
      el("confirm-clear").disabled = false;
      el("cancel-clear").disabled = false;
    }
  });
}

function initialTheme() {
  try {
    const stored = localStorage.getItem("ctdp-theme");
    if (stored === "light" || stored === "dark") return stored;
  } catch {
    /* Private browser storage may be disabled. */
  }
  return document.documentElement.dataset.theme === "light" ? "light" : "dark";
}
setTheme(initialTheme());
el("theme-toggle").addEventListener("click", () => {
  const name = document.documentElement.dataset.theme === "light" ? "dark" : "light";
  setTheme(name);
  try { localStorage.setItem("ctdp-theme", name); } catch { /* Private browser storage may be disabled. */ }
});
document.querySelector(".skip-link").addEventListener("click", (event) => {
  event.preventDefault();
  el("main").focus();
});
window.addEventListener("hashchange", () => selectView(true));
document.addEventListener("visibilitychange", () => {
  if (!document.hidden && uiConfig) refresh();
});
el("retry-connection").addEventListener("click", loadSettings);
for (const action of ["start", "pause", "stop", "reset"]) {
  el(action + "-replay").addEventListener("click", () => replayAction(action));
}
el("replay-speed").addEventListener("change", () => replayAction("speed"));
initAlerts();
initUpload();
initClear();
selectView();
await loadSettings();

// Wait for the last request before polling again. Fast replay needs a shorter refresh interval.
async function poll() {
  if (document.hidden) {
    setTimeout(poll, 5000);
    return;
  }
  if (!replayBusy) await (uiConfig ? refresh() : loadSettings());
  setTimeout(poll, replay?.phase === "running" ? 550 : 2000);
}
setTimeout(poll, 550);
