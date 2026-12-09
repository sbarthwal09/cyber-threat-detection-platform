/** Chart.js views backed by the existing statistics API. */
import { el, node, number, reduceMotion } from "./ui.js";

const clock = new Intl.DateTimeFormat(undefined, { hour: "2-digit", minute: "2-digit" });
let charts;

function color(name) {
  return getComputedStyle(document.documentElement).getPropertyValue("--" + name).trim();
}

function legend(id, labels, values, colors) {
  const rows = labels.map((label, index) => {
    const dot = node("span", "", "swatch");
    dot.style.background = colors[index];
    const row = node("li");
    row.append(dot, node("span", label), node("strong", number(values[index])));
    return row;
  });
  el(id).replaceChildren(...rows);
}

function createCharts() {
  const shared = {
    responsive: true, maintainAspectRatio: false, color: color("muted"),
    animation: { duration: reduceMotion() ? 0 : 420 },
    plugins: { legend: { display: false } },
  };
  const doughnut = (id, colors) => new window.Chart(el(id), {
    type: "doughnut",
    data: { labels: [], datasets: [{ data: [], backgroundColor: colors, borderColor: color("surface"), borderWidth: 2 }] },
    options: { ...shared, cutout: "69%" },
  });
  return {
    time: new window.Chart(el("time-chart"), {
      type: "line",
      data: { labels: [], datasets: [{
        data: [], borderColor: color("accent"), backgroundColor: color("accent-soft"),
        fill: true, pointRadius: 2, tension: .25,
      }] },
      options: { ...shared, scales: {
        x: { ticks: { color: color("muted"), maxTicksLimit: 5 }, grid: { display: false } },
        y: { beginAtZero: true, suggestedMax: 1, ticks: { color: color("muted"), precision: 0 }, grid: { color: color("line") } },
      } },
    }),
    category: doughnut("category-chart", [color("accent"), color("blue"), color("gold"), color("violet")]),
    severity: doughnut("severity-chart", [color("blue"), color("gold"), color("red")]),
  };
}

function showChartError() {
  for (const name of ["time", "category", "severity"]) {
    const wrap = el(name + "-wrap");
    if (!wrap || wrap.dataset.failed) continue;
    wrap.dataset.failed = "true";
    wrap.classList.remove("skeleton");
    wrap.replaceChildren(node("p", "Charts could not load. Reload the page.", "chart-fallback"));
  }
}

export function paintCharts(stats) {
  if (!stats || el("overview").hidden) return;
  if (!window.Chart) {
    showChartError();
    return;
  }
  charts ??= createCharts();
  const groups = {
    time: stats.alerts_over_time.map(({ minute, count }) => [clock.format(new Date(minute)), count]),
    category: Object.entries(stats.attack_categories),
    severity: Object.entries(stats.severity),
  };
  for (const [name, entries] of Object.entries(groups)) {
    const labels = entries.map(([label]) => label);
    const values = entries.map(([, value]) => value);
    const chart = charts[name];
    const signature = JSON.stringify(entries);
    if (chart.signature === signature) continue;
    chart.signature = signature;
    chart.data.labels = labels;
    chart.data.datasets[0].data = values;
    chart.canvas.setAttribute("aria-label", entries.map(([label, value]) => `${label}: ${value}`).join(", "));
    el(name + "-wrap").classList.remove("skeleton");
    if (name !== "time") {
      el(name + "-empty").hidden = values.some((value) => value > 0);
      legend(name + "-legend", labels, values, chart.data.datasets[0].backgroundColor);
    }
    chart.update();
  }
}

export function restyleCharts(stats) {
  if (charts) Object.values(charts).forEach((chart) => chart.destroy());
  charts = undefined;
  paintCharts(stats);
}
