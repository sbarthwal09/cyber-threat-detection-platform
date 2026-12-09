"""Check how stable the selected models are across five stratified folds.

This does not touch the official test split or replace the deployed bundle. It
answers a narrower question than `ml.train`: would the same XGBoost settings
generalise similarly if the training file were divided differently?
"""

import json
from pathlib import Path

import numpy as np
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.utils.class_weight import compute_sample_weight
from threadpoolctl import threadpool_limits

from ml.data import BINARY_CLASSES, CATEGORIES, load_nsl_kdd
from ml.evaluate import score_predictions
from ml.preprocess import make_preprocessor
from ml.train import SEED, encode_labels, model_candidates

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
DOCS = ROOT / "docs"
FOLDS = 5


def make_pipeline() -> Pipeline:
    """Reuse the selected XGBoost settings and the dense preprocessing it expects."""
    return Pipeline([
        ("preprocess", make_preprocessor(dense=True)),
        ("model", model_candidates()["XGBoost"]),
    ])


def summarise(scores: list[dict], metric: str) -> dict:
    values = np.asarray([score[metric] for score in scores], dtype=float)
    return {"mean": float(values.mean()), "std": float(values.std(ddof=1))}


def evaluate() -> dict:
    features, categories = load_nsl_kdd(RAW / "KDDTrain+.txt")
    splitter = StratifiedKFold(n_splits=FOLDS, shuffle=True, random_state=SEED)
    report = {"folds": FOLDS, "rows": len(categories), "seed": SEED, "tasks": {}}
    for task, classes in {"binary": BINARY_CLASSES, "multiclass": CATEGORIES}.items():
        labels = encode_labels(categories, classes)
        fold_scores = []
        for train_index, test_index in splitter.split(features, labels):
            pipeline = make_pipeline()
            weights = compute_sample_weight("balanced", labels[train_index])
            pipeline.fit(
                features.iloc[train_index], labels[train_index], model__sample_weight=weights,
            )
            scores = score_predictions(
                labels[test_index], pipeline.predict_proba(features.iloc[test_index]), classes,
            )
            fold_scores.append({
                "accuracy": scores["accuracy"], "precision": scores["precision"],
                "recall": scores["recall"], "f1": scores["f1"],
            })
        report["tasks"][task] = {
            "folds": fold_scores,
            "accuracy": summarise(fold_scores, "accuracy"),
            "precision": summarise(fold_scores, "precision"),
            "recall": summarise(fold_scores, "recall"),
            "f1": summarise(fold_scores, "f1"),
        }
    return report


def render(report: dict) -> str:
    lines = [
        "# Selected-model stability", "",
        f"Five stratified folds over the {report['rows']:,} official training rows (seed {report['seed']}).",
        "Each fold refits the preprocessing and the selected XGBoost settings. The official test",
        "file is not used here, and the deployed bundle is unchanged.", "",
        "| Task | Accuracy | Precision | Recall | F1 |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for task in ("binary", "multiclass"):
        values = report["tasks"][task]
        label = "Binary (Attack)" if task == "binary" else "Five-class (macro)"
        lines.append(
            f"| {label} | {values['accuracy']['mean']:.4f} ± {values['accuracy']['std']:.4f} "
            f"| {values['precision']['mean']:.4f} ± {values['precision']['std']:.4f} "
            f"| {values['recall']['mean']:.4f} ± {values['recall']['std']:.4f} "
            f"| {values['f1']['mean']:.4f} ± {values['f1']['std']:.4f} |"
        )
    lines.extend([
        "", "Values are mean ± sample standard deviation across folds. These folds share the",
        "training distribution, so they score much higher than the official test set. NSL-KDD's",
        "test file contains different attack mixes and patterns; the gap is expected and is why",
        "the official test scores in [results.md](results.md) remain the reported benchmark.",
        "The small fold spread supports the original validation-based choice.", "",
    ])
    return "\n".join(lines)


if __name__ == "__main__":
    with threadpool_limits(limits=3):
        result = evaluate()
    DOCS.joinpath("stability.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    DOCS.joinpath("stability.md").write_text(render(result), encoding="utf-8")
    print("Wrote docs/stability.md and docs/stability.json")
