"""Compute scores and draw reproducible figures from held-out predictions."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    accuracy_score,
    confusion_matrix,
    precision_recall_fscore_support,
    roc_auc_score,
    roc_curve,
)


def score_predictions(truth, probabilities, classes: list[str], *, predictions=None) -> dict:
    """Report binary positive-class or multiclass macro averages and per-class scores."""
    binary = len(classes) == 2
    labels = list(range(len(classes)))
    if predictions is None:
        predictions = probabilities.argmax(axis=1)
    precision, recall, f1, support = precision_recall_fscore_support(
        truth, predictions, labels=labels, zero_division=0
    )

    def average(values):
        return float(values[1] if binary else values.mean())

    scores = {
        "accuracy": float(accuracy_score(truth, predictions)),
        "precision": average(precision),
        "recall": average(recall),
        "f1": average(f1),
        "confusion_matrix": confusion_matrix(truth, predictions, labels=labels).tolist(),
        "per_class": {
            name: {
                "precision": float(precision[index]),
                "recall": float(recall[index]),
                "f1": float(f1[index]),
                "support": int(support[index]),
            }
            for index, name in enumerate(classes)
        },
    }
    if binary:
        scores["roc_auc"] = float(roc_auc_score(truth, probabilities[:, 1]))
    return scores


def compare_attack_thresholds(truth, probabilities) -> list[dict]:
    """Compare lower cutoffs with the deployed binary argmax on validation rows."""
    attack = np.asarray(truth) == 1
    baseline = probabilities.argmax(axis=1) == 1
    rows = []
    for threshold in (0.50, 0.40, 0.30, 0.20, 0.10):
        detected = baseline if threshold == 0.50 else probabilities[:, 1] > threshold
        additional = detected & ~baseline
        gained = int((additional & attack).sum())
        extra_false = int((additional & ~attack).sum())
        rows.append({
            "threshold": threshold,
            "missed_attacks": int((~detected & attack).sum()),
            "false_alerts": int((detected & ~attack).sum()),
            "additional_attacks": gained,
            "additional_false_alerts": extra_false,
            "false_alerts_per_additional_attack": extra_false / gained if gained else None,
        })
    return rows


def save_confusion_matrices(results: dict, classes: list[str], path: Path) -> None:
    """Show both row-normalized color and raw counts so rare classes remain visible."""
    figure, axes = plt.subplots(2, 2, figsize=(10, 8), layout="constrained")
    for axis, (name, scores) in zip(axes.flat, results.items()):
        matrix = np.asarray(scores["confusion_matrix"])
        normalized = matrix / matrix.sum(axis=1, keepdims=True)
        display = ConfusionMatrixDisplay(normalized, display_labels=classes)
        display.plot(ax=axis, cmap="Blues", colorbar=False, im_kw={"vmin": 0, "vmax": 1})
        for value, label in zip(matrix.flat, display.text_.flat):
            label.set_text(str(value))
            label.set_fontsize(8)
        axis.set_title(name)
    for axis in list(axes.flat)[len(results):]:
        axis.set_visible(False)
    figure.suptitle("NSL-KDD official test set · color by row share, labels show counts")
    figure.savefig(path, dpi=150)
    plt.close(figure)


def save_roc(truth, scores: dict, path: Path) -> None:
    """Plot the attack detection trade-off across thresholds for every binary model."""
    figure, axis = plt.subplots(figsize=(7, 5), layout="constrained")
    for name, attack_score in scores.items():
        false_positive, true_positive, _ = roc_curve(truth, attack_score)
        axis.plot(false_positive, true_positive,
                  label=f"{name} ({roc_auc_score(truth, attack_score):.4f})")
    axis.plot([0, 1], [0, 1], "--", color="gray", label="Chance")
    axis.set(xlabel="False positive rate", ylabel="True positive rate",
             title="Binary ROC · NSL-KDD official test set")
    axis.legend(loc="lower right")
    figure.savefig(path, dpi=150)
    plt.close(figure)


def save_importance(pipeline, name: str, path: Path) -> str:
    """Merge encoded levels by original feature and show the leading 15 features."""
    from ml.data import CATEGORICAL, NUMERIC

    transformer = pipeline.named_steps["preprocess"]
    model = pipeline.named_steps["model"]
    if hasattr(model, "coef_"):
        importance = np.abs(model.coef_).mean(axis=0)
        method = "Mean absolute standardized coefficient"
    else:
        importance = model.feature_importances_
        method = "Normalized split gain" if name == "XGBoost" else "Impurity reduction"
    totals = dict(zip(NUMERIC, map(float, importance[:len(NUMERIC)])))
    offset = len(NUMERIC)
    for field, levels in zip(CATEGORICAL, transformer.named_transformers_["categorical"].categories_):
        totals[field] = float(importance[offset:offset + len(levels)].sum())
        offset += len(levels)
    ranked = sorted(totals.items(), key=lambda item: item[1])[-15:]
    fields, values = zip(*ranked)
    figure, axis = plt.subplots(figsize=(8, 6), layout="constrained")
    axis.barh(fields, values, color="#1b766d")
    axis.set(xlabel=method, title=f"Feature importance · {name}")
    figure.savefig(path, dpi=150)
    plt.close(figure)
    return method
