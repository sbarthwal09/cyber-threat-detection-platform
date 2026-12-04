/** Small helpers shared by the page modules. Dynamic text always uses textContent. */
export const el = (id) => document.getElementById(id);
const formatter = new Intl.NumberFormat();
export const number = (value) => formatter.format(value);
export const percent = (value) => (value * 100).toFixed(1) + "%";
export const dateTime = (value) => new Date(value).toLocaleString();
export const sourceName = (source) => source === "upload" ? "CSV upload" : "Replay";
export const reduceMotion = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

export function node(tag, text = "", className = "") {
  const item = document.createElement(tag);
  item.textContent = text;
  item.className = className;
  return item;
}

export function severityPill(level) {
  return node("span", level, "pill " + level.toLowerCase());
}

export function addRow(table, values) {
  const row = table.insertRow();
  for (const value of values) {
    const cell = row.insertCell();
    if (value instanceof HTMLElement) cell.append(value);
    else cell.textContent = value ?? "—";
  }
  return row;
}

export async function api(path, options = {}, format = "json") {
  const response = await fetch(path, { cache: "no-store", ...options });
  if (!response.ok) {
    const { detail } = await response.json().catch(() => ({}));
    const message = Array.isArray(detail) ? detail[0]?.msg : detail;
    throw new Error(message || `Request failed (${response.status}).`);
  }
  return format === "blob" ? response.blob() : response.json();
}

export function post(path, body) {
  return api(path, {
    method: "POST",
    ...(body && { headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }),
  });
}

export function toast(message, kind = "") {
  const item = node("p", message, "toast " + kind);
  el("toasts").append(item);
  setTimeout(() => item.remove(), 4500);
}

export function setNotice(id, message) {
  const item = el(id);
  item.textContent = message;
  item.hidden = !message;
}
