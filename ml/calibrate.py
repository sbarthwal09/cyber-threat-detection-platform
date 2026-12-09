"""Measure how well the saved model scores match observed outcomes.

This is an evaluation only: it does not change the deployed bundle. Calibrators
are fitted on the validation split and scored on the untouched official test set.
"""

import json
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression
from sklearn.model_selection import train_test_split

from ml.data import BINARY_CLASSES, CATEGORIES, load_nsl_kdd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
DOCS = ROOT / "docs"
FIGURES = DOCS / "figures"
ARTIFACT = ROOT / "artifacts" / "best_models.joblib"
SEED = 42
BINS = np.linspace(0, 1, 11)


def fit_calibrators(probabilities: np.ndarray, truth: np.ndarray) -> list[IsotonicRegression]:
    """Fit one-vs-rest isotonic maps so each class score is empirically calibrated."""
    calibrators = []
    for index in range(probabilities.shape[1]):
        calibrator = IsotonicRegression(out_of_bounds="clip", y_min=0.0, y_max=1.0)
        calibrator.fit(probabilities[:, index], (truth == index).astype(int))
        calibrators.append(calibrator)
    return calibrators


def apply_calibrators(probabilities: np.ndarray, calibrators: list[IsotonicRegression]) -> np.ndarray:
    """Renormalize calibrated one-vs-rest scores into a distribution."""
    calibrated = np.column_stack([
        calibrator.predict(probabilities[:, index]) for index, calibrator in enumerate(calibrators)
    ])
    totals = calibrated.sum(axis=1, keepdims=True)
    return np.divide(calibrated, totals, out=probabilities.copy(), where=totals > 0)


def expected_calibration_error(probabilities: np.ndarray, truth: np.ndarray) -> float:
    """Average |accuracy - confidence| across ten confidence bins."""
    confidence = probabilities.max(axis=1)
    correct = probabilities.argmax(axis=1) == truth
    error = 0.0
    for low, high in zip(BINS[:-1], BINS[1:]):
        mask = (confidence >= low) & (confidence <= high) if low == 0 else (confidence > low) & (confidence <= high)
        if mask.any():
            error += mask.mean() * abs(correct[mask].mean() - confidence[mask].mean())
    return float(error)


def score(probabilities: np.ndarray, truth: np.ndarray) -> dict:
    """Report ranking-free calibration and accuracy measures."""
    one_hot = np.eye(probabilities.shape[1])[truth]
    return {
        "accuracy": float((probabilities.argmax(axis=1) == truth).mean()),
        "brier": float(np.mean(np.sum((probabilities - one_hot) ** 2, axis=1))),
        "ece": expected_calibration_error(probabilities, truth),
    }


def reliability(probabilities: np.ndarray, truth: np.ndarray) -> tuple[list[float], list[float]]:
    """Observed accuracy and mean confidence for each nonempty confidence bin."""
    confidence = probabilities.max(axis=1)
    correct = probabilities.argmax(axis=1) == truth
    centres, observed = [], []
    for low, high in zip(BINS[:-1], BINS[1:]):
        mask = (confidence >= low) & (confidence <= high) if low == 0 else (confidence > low) & (confidence <= high)
        if mask.any():
            centres.append(float(confidence[mask].mean()))
            observed.append(float(correct[mask].mean()))
    return centres, observed


def encode(categories: pd.Series, classes: list[str]) -> np.ndarray:
    """Encode labels in the same fixed class order used for training."""
    labels = categories.where(categories.eq("Normal"), "Attack") if len(classes) == 2 else categories
    return pd.Categorical(labels, categories=classes).codes


def evaluate() -> dict:
    bundle = joblib.load(ARTIFACT)
    all_x, all_y = load_nsl_kdd(RAW / "KDDTrain+.txt")
    _, validation_x, _, validation_y = train_test_split(
        all_x, all_y, test_size=0.20, random_state=SEED, stratify=all_y,
    )
    test_x, test_y = load_nsl_kdd(RAW / "KDDTest+.txt")
    tasks = {"binary": BINARY_CLASSES, "multiclass": CATEGORIES}
    report = {"bins": len(BINS) - 1, "validation_rows": len(validation_y), "test_rows": len(test_y)}
    figure, axes = plt.subplots(1, 2, figsize=(10, 4.6), layout="constrained")
    for axis, (task, classes) in zip(axes, tasks.items()):
        pipeline = bundle["models"][task]
        validation_truth = encode(validation_y, classes)
        test_truth = encode(test_y, classes)
        calibrators = fit_calibrators(pipeline.predict_proba(validation_x), validation_truth)
        raw = pipeline.predict_proba(test_x)
        calibrated = apply_calibrators(raw, calibrators)
        report[task] = {"raw": score(raw, test_truth), "calibrated": score(calibrated, test_truth)}
        for name, probabilities, style in (("Raw", raw, "--"), ("Isotonic", calibrated, "-")):
            centres, observed = reliability(probabilities, test_truth)
            axis.plot(centres, observed, style, marker="o", label=f"{name} (ECE {expected_calibration_error(probabilities, test_truth):.3f})")
        axis.plot([0, 1], [0, 1], color="gray", linewidth=1, label="Perfect")
        axis.set(
            xlabel="Mean confidence", ylabel="Observed accuracy",
            title=("Binary" if task == "binary" else "Five-class") + " reliability",
            xlim=(0, 1), ylim=(0, 1),
        )
        axis.legend(loc="lower right", fontsize=8)
    figure.suptitle("NSL-KDD official test set · calibration before and after isotonic fitting")
    FIGURES.mkdir(parents=True, exist_ok=True)
    figure.savefig(FIGURES / "calibration.png", dpi=150)
    plt.close(figure)
    return report


def render(report: dict) -> str:
    lines = [
        "# Score calibration", "",
        "The dashboard displays model scores directly. This report measures how closely those",
        "scores match observed outcomes on the official test set, and what isotonic calibration",
        "would change. Calibrators were fitted on the 25,195-row validation split; the deployed",
        "bundle was not modified.", "",
        f"Test rows: {report['test_rows']:,}. Lower Brier and ECE are better; accuracy is unchanged",
        "by a monotonic calibration unless it changes the argmax.", "",
        "| Task | Brier (raw) | Brier (calibrated) | ECE (raw) | ECE (calibrated) | Accuracy (raw) |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for task in ("binary", "multiclass"):
        values = report[task]
        lines.append(
            f"| {'Binary' if task == 'binary' else 'Five-class'} | {values['raw']['brier']:.4f} "
            f"| {values['calibrated']['brier']:.4f} | {values['raw']['ece']:.4f} "
            f"| {values['calibrated']['ece']:.4f} | {values['raw']['accuracy']:.4f} |"
        )
    binary = report["binary"]
    improved = binary["calibrated"]["ece"] < binary["raw"]["ece"]
    lines.extend([
        "", "![Reliability curves](figures/calibration.png)", "",
        "## Reading the result", "",
        f"Isotonic fitting {'reduces' if improved else 'does not reduce'} the binary expected calibration error "
        f"({binary['raw']['ece']:.4f} to {binary['calibrated']['ece']:.4f}). The five-class scores remain much "
        "harder to calibrate because R2L and U2R are rare and are often assigned to the wrong category.",
        "",
        "The deployed app keeps the raw scores so the reported metrics and the live dashboard stay",
        "consistent. A production deployment that needs honest probabilities should fit calibration",
        "on a held-out split and re-evaluate the cascade before switching the bundle.",
        "",
    ])
    return "\n".join(lines)


if __name__ == "__main__":
    result = evaluate()
    DOCS.joinpath("calibration.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    DOCS.joinpath("calibration.md").write_text(render(result), encoding="utf-8")
    print("Wrote docs/calibration.md, docs/calibration.json and docs/figures/calibration.png")
