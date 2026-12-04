/** Alert feed, history query controls, and the keyboard-accessible details drawer. */
import { addRow, api, dateTime, el, node, number, percent, setNotice, severityPill, sourceName, toast } from "./ui.js";

const filters = el("filters");
let query = new URLSearchParams();
let page = 1;
let sort = "time";
let order = "desc";
let requestId = 0;
let detailId = 0;
let previousResult = "";

function alertKey(alert) {
  return `${alert.id}:${alert.created_at}`;
}

export function paintFeed(alerts) {
  const list = el("feed-list");
  const existing = new Map([...list.children].map((item) => [item.dataset.key, item]));
  alerts.forEach((alert, index) => {
    const key = alertKey(alert);
    let item = existing.get(key);
    if (!item) {
      item = node("li", "", "feed-new");
      item.dataset.key = key;
      const button = node("button");
      button.type = "button";
      const label = node("span");
      label.append(node("strong", alert.category), node("small", " · " + sourceName(alert.source)));
      const time = node("time", dateTime(alert.created_at));
      time.dateTime = alert.created_at;
      button.append(severityPill(alert.severity), label, time);
      button.addEventListener("click", () => showAlert(alert.id));
      item.append(button);
    }
    if (list.children[index] !== item) list.insertBefore(item, list.children[index] ?? null);
    existing.delete(key);
  });
  for (const item of existing.values()) item.remove();
  el("feed-loading").hidden = true;
  el("feed-empty").hidden = alerts.length > 0;
}

function parameters(includePage) {
  const params = new URLSearchParams(query);
  params.set("sort", sort);
  params.set("order", order);
  if (includePage) params.set("page", page);
  return params;
}

export async function refreshAlerts() {
  const request = ++requestId;
  try {
    const result = await api("/api/alerts/page?" + parameters(true));
    if (request !== requestId) return;
    page = result.page;
    setNotice("alerts-error", "");
    el("alerts-loading").hidden = true;
    el("export-alerts").disabled = result.total === 0;
    el("pagination").hidden = result.total === 0;
    el("alerts-empty").hidden = result.total > 0;
    el("alerts-empty").textContent = query.size ? "No alerts match these filters." : "No alerts yet. Start replay or upload a CSV.";
    const end = Math.min(result.total, page * result.size);
    const start = result.total ? (page - 1) * result.size + 1 : 0;
    el("page-status").textContent = `${number(start)}–${number(end)} of ${number(result.total)} alerts`;
    el("previous-page").disabled = page === 1;
    el("next-page").disabled = end >= result.total;
    const signature = JSON.stringify(result.items);
    if (signature === previousResult) return;
    previousResult = signature;
    const table = el("alerts-body");
    const focused = document.activeElement?.dataset.alertKey;
    table.replaceChildren();
    for (const alert of result.items) {
      const button = node("button", "Details", "button quiet");
      button.type = "button";
      button.dataset.alertKey = alertKey(alert);
      button.setAttribute("aria-label", `Details for alert ${alert.id}`);
      button.addEventListener("click", () => showAlert(alert.id));
      addRow(table, [dateTime(alert.created_at), severityPill(alert.severity),
        alert.category, sourceName(alert.source), percent(alert.confidence), button]);
      if (focused === button.dataset.alertKey) button.focus({ preventScroll: true });
    }
  } catch (error) {
    if (request !== requestId) return;
    el("alerts-loading").hidden = true;
    el("export-alerts").disabled = true;
    setNotice("alerts-error", `Could not load alerts. ${error.message}`);
  }
}

function detailList(entries) {
  const details = node("dl", "", "detail-list");
  for (const [label, value] of entries) details.append(node("dt", label), node("dd", value));
  return details;
}

function probabilityList(scores) {
  const list = node("ul", "", "score-list");
  for (const [label, score] of Object.entries(scores)) {
    const item = node("li");
    const bar = node("meter");
    bar.max = 1;
    bar.value = score;
    bar.setAttribute("aria-label", label + " probability");
    item.append(node("span", label), bar, node("span", percent(score)));
    list.append(item);
  }
  return list;
}

async function showAlert(id) {
  const request = ++detailId;
  const drawer = el("alert-drawer");
  const body = el("alert-detail");
  el("detail-title").textContent = `Alert ${id}`;
  body.replaceChildren(node("p", "Loading alert details…", "skeleton"));
  if (!drawer.open) drawer.showModal();
  try {
    const alert = await api("/api/alerts/" + id);
    if (!drawer.open || request !== detailId) return;
    const header = node("div", "", "detail-summary");
    header.append(severityPill(alert.severity), node("strong", alert.category));
    body.replaceChildren(header, node("p", alert.severity_reason), detailList([
      ["Timestamp", dateTime(alert.created_at)], ["Source", sourceName(alert.source)],
      ["Predicted category", alert.category], ["Binary confidence", percent(alert.confidence)],
    ]));
    if (!alert.probabilities || !alert.record) {
      body.append(node("h3", "Recorded context"),
        node("p", "Input fields and class probabilities are available for alerts created after the dashboard upgrade."));
      return;
    }
    body.append(node("h3", "Binary probabilities"), probabilityList(alert.probabilities.binary),
      node("h3", "Category probabilities"), probabilityList(alert.probabilities.multiclass),
      node("h3", "Connection fields"), detailList([
        ["Protocol", alert.record.protocol_type], ["Service", alert.record.service], ["Flag", alert.record.flag],
        ["Source bytes", number(alert.record.src_bytes)], ["Destination bytes", number(alert.record.dst_bytes)],
        ["Duration (seconds)", number(alert.record.duration)], ["Same-host connections", number(alert.record.count)],
        ["Same-service connections", number(alert.record.srv_count)],
      ]));
  } catch (error) {
    if (drawer.open && request === detailId) body.replaceChildren(node("p", error.message, "notice error"));
  }
}

async function exportAlerts() {
  const button = el("export-alerts");
  button.disabled = true;
  try {
    const csv = await api("/api/alerts/export.csv?" + parameters(false), {}, "blob");
    const url = URL.createObjectURL(csv);
    const link = node("a");
    link.href = url;
    link.download = "filtered-alerts.csv";
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    toast("Filtered alerts exported.");
  } catch (error) {
    toast(`Export failed. ${error.message}`, "error");
  } finally {
    button.disabled = el("pagination").hidden;
  }
}

export function initAlerts() {
  filters.addEventListener("submit", (event) => {
    event.preventDefault();
    const next = new URLSearchParams();
    for (const [name, value] of new FormData(filters)) {
      if (value) next.set(name, name === "since" || name === "until" ? new Date(value).toISOString() : value.trim());
    }
    if (next.has("since") && next.has("until") && next.get("since") > next.get("until")) {
      setNotice("alerts-error", "Choose an end time after the start time.");
      return;
    }
    query = next;
    page = 1;
    refreshAlerts();
  });
  filters.addEventListener("reset", () => {
    query = new URLSearchParams();
    page = 1;
    refreshAlerts();
  });
  for (const button of document.querySelectorAll("[data-sort]")) {
    button.addEventListener("click", () => {
      order = sort === button.dataset.sort && order === "asc" ? "desc" : "asc";
      sort = button.dataset.sort;
      for (const header of el("alerts-table").querySelectorAll("[aria-sort]")) header.removeAttribute("aria-sort");
      button.parentElement.setAttribute("aria-sort", order === "asc" ? "ascending" : "descending");
      page = 1;
      refreshAlerts();
    });
  }
  el("previous-page").addEventListener("click", () => { page = Math.max(1, page - 1); refreshAlerts(); });
  el("next-page").addEventListener("click", () => { page += 1; refreshAlerts(); });
  el("export-alerts").addEventListener("click", exportAlerts);
}
