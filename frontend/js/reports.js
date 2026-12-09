/** Present the committed benchmark as tables and figures, without recomputing it. */
import { addRow, api, el, node, number, percent, setNotice } from "./ui.js";

let reportPromise;
let metrics;

function loadReport() {
  reportPromise ??= api("/api/metrics").catch((error) => {
    reportPromise = undefined;
    throw error;
  });
  return reportPromise;
}

function setFigure(imageId, errorId, src, alt) {
  const image = el(imageId);
  const error = el(errorId);
  image.hidden = false;
  error.hidden = true;
  image.alt = alt;
  image.onerror = () => {
    image.hidden = true;
    error.hidden = false;
  };
  image.src = src;
}

function showTask() {
  const key = el("metric-task").value;
  const task = metrics.tasks[key];
  el("evaluation-context").textContent =
    `${number(metrics.split.test.rows)} test records · ${key === "binary" ? "Attack-class scores" : "Macro-averaged scores"}`;
  const table = el("metrics-body");
  table.replaceChildren();
  el("auc-header").hidden = key !== "binary";
  for (const [model, score] of Object.entries(task.test)) {
    const values = [task.validation[model].f1, score.accuracy, score.precision, score.recall, score.f1];
    if (key === "binary") values.push(score.roc_auc);
    const label = node("span", model, model === task.selected_model ? "champion" : "");
    if (model === task.selected_model) label.append(node("small", " · Selected"));
    addRow(table, [label, ...values.map((value) => value.toFixed(4))]);
  }
  const perClass = task.test[task.selected_model].per_class;
  const perClassBody = el("per-class-body");
  perClassBody.replaceChildren();
  for (const [name, score] of Object.entries(perClass)) {
    addRow(perClassBody, [name, score.precision.toFixed(4), score.recall.toFixed(4),
      score.f1.toFixed(4), number(score.support)]);
  }
  el("per-class-context").textContent = `${task.selected_model} on the ${number(metrics.split.test.rows)} test records.`;
  el("per-class-card").hidden = false;
  setFigure("matrix-image", "matrix-error", `/figures/${key}_confusion_matrices.png`,
    `${key === "binary" ? "Binary" : "Five-class"} test-set confusion matrices for each model`);
  setFigure("importance-image", "importance-error", `/figures/${key}_feature_importance.png`,
    `Feature importance for the selected ${task.selected_model} model`);
  el("roc-figure").hidden = key !== "binary";
  if (key === "binary") {
    setFigure("roc-image", "roc-error", "/figures/binary_roc.png", "ROC curves for the binary models");
  }
  const thresholds = metrics.validation_attack_thresholds;
  el("threshold-report").hidden = key !== "binary" || !thresholds?.length;
  if (!el("threshold-report").hidden) {
    el("threshold-context").textContent = `Compared with the deployed 0.50 cutoff on ${number(metrics.split.validation.rows)} validation records.`;
    const body = el("threshold-body");
    body.replaceChildren();
    for (const row of thresholds) {
      addRow(body, [row.threshold.toFixed(2), number(row.missed_attacks), number(row.false_alerts),
        number(row.additional_attacks), number(row.additional_false_alerts),
        row.false_alerts_per_additional_attack?.toFixed(2) ?? "—"]);
    }
  }
}

export async function showPerformance() {
  el("performance-loading").hidden = false;
  setNotice("performance-error", "");
  try {
    metrics = await loadReport();
    const classes = metrics.deployed_cascade_test.per_class;
    el("recall-note").textContent =
      `The deployed detector recognised ${percent(classes.R2L.recall)} of R2L and ${percent(classes.U2R.recall)} of U2R records. Most examples of these two categories were missed or assigned another category.`;
    showTask();
    el("performance-content").hidden = false;
  } catch (error) {
    setNotice("performance-error", `The benchmark report could not load. ${error.message}`);
  } finally {
    el("performance-loading").hidden = true;
  }
}

export async function showAbout() {
  const team = api("/static/team.json").then(({ members }) => {
    setNotice("team-error", "");
    el("team-list").replaceChildren(...members.map((member) => node("li", member)));
  }).catch((error) => setNotice("team-error", error.message));
  const report = loadReport().then((data) => {
    const total = Object.values(data.split).reduce((sum, split) => sum + split.rows, 0);
    el("dataset-summary").textContent = `${data.dataset} contains ${number(total)} connection records with ${number(data.feature_count)} input features each. ${number(data.split.test.rows)} records form the official test split.`;
    const packages = ["Python", "fastapi", "SQLite", "scikit-learn", "XGBoost"];
    const names = { fastapi: "FastAPI" };
    const entries = [
      ...packages.map((key) => `${names[key] ?? key} ${data.versions[key]}`),
      "HTML, CSS, JavaScript and Chart.js",
    ];
    el("tech-stack").replaceChildren(...entries.map((item) => node("li", item)));
  }).catch(() => {
    el("dataset-summary").textContent = "The benchmark details could not load. Open this page again to retry.";
  });
  const models = api("/api/health").then((data) => {
    const selected = data.models ?? {};
    el("selected-models").textContent = selected.binary
      ? `Selected models: ${selected.binary} (binary) and ${selected.multiclass} (five-class).`
      : "The model bundle is unavailable. Check MODEL_PATH and restart the server.";
  }).catch(() => {
    el("selected-models").textContent = "Model information is unavailable.";
  });
  await Promise.all([team, report, models]);
}

el("metric-task").addEventListener("change", showTask);
