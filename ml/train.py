"""Train both NSL-KDD tasks and regenerate the reports and trusted model artifact."""

import hashlib
import json
from pathlib import Path
from platform import python_version
from sqlite3 import sqlite_version

import joblib
import pandas as pd
from importlib.metadata import version
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier
from sklearn.utils.class_weight import compute_sample_weight
from threadpoolctl import threadpool_limits

from ml.data import BINARY_CLASSES, CATEGORIES, FEATURES, load_nsl_kdd
from ml.download import RAW, FILES
from ml.evaluate import compare_attack_thresholds, save_confusion_matrices, save_importance, save_roc, score_predictions
from ml.predict import predict_connections
from ml.preprocess import make_preprocessor

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
ARTIFACT = ROOT / "artifacts" / "best_models.joblib"
SEED = 42


def model_candidates() -> dict:
    """Keep fixed, modest model sizes so a laptop can reproduce the experiment."""
    candidates = {
        "Logistic Regression": LogisticRegression(max_iter=2400, tol=1e-3, random_state=SEED),
        "Decision Tree": DecisionTreeClassifier(max_depth=16, min_samples_leaf=3, random_state=SEED),
        "Random Forest": RandomForestClassifier(
            n_estimators=120, max_depth=18, min_samples_leaf=2, n_jobs=3, random_state=SEED
        ),
    }
    try:
        from xgboost import XGBClassifier
    except (ImportError, OSError) as error:
        print(f"XGBoost unavailable; training the three baseline models. {error}", flush=True)
    else:
        candidates["XGBoost"] = XGBClassifier(
            n_estimators=120, max_depth=5, learning_rate=0.14, n_jobs=3,
            tree_method="hist", random_state=SEED,
        )
    return candidates


def encode_labels(categories: pd.Series, classes: list[str]):
    """Keep probability-column order fixed, including for XGBoost's integer labels."""
    labels = categories.where(categories.eq("Normal"), "Attack") if len(classes) == 2 else categories
    return pd.Categorical(labels, categories=classes).codes


def fit_candidates(task: str, fit_x, fit_y, val_x, val_y, classes: list[str]) -> tuple[dict, dict]:
    """Fit once per model and evaluate each fit on validation data."""
    weights = compute_sample_weight("balanced", fit_y)
    pipelines, validation = {}, {}
    for name, estimator in model_candidates().items():
        print(f"Training {task} · {name}", flush=True)
        # XGBoost treats absent sparse values as missing. Pass dense numeric zeros explicitly.
        pipeline = Pipeline([
            ("preprocess", make_preprocessor(dense=name == "XGBoost")),
            ("model", estimator),
        ])
        pipeline.fit(fit_x, fit_y, model__sample_weight=weights)
        validation[name] = score_predictions(val_y, pipeline.predict_proba(val_x), classes)
        pipelines[name] = pipeline
    return pipelines, validation


def evaluate_task(task: str, fitted: dict, test_x, test_y, classes: list[str], figures: Path) -> None:
    """Evaluate locked models on test and create plots."""
    test, attack_scores = {}, {}
    for name, pipeline in fitted["pipelines"].items():
        probabilities = pipeline.predict_proba(test_x)
        test[name] = score_predictions(test_y, probabilities, classes)
        if task == "binary":
            attack_scores[name] = probabilities[:, 1]
    fitted["report"]["test"] = test
    save_confusion_matrices(test, classes, figures / f"{task}_confusion_matrices.png")
    if attack_scores:
        save_roc(test_y, attack_scores, figures / "binary_roc.png")
    winner = fitted["report"]["selected_model"]
    fitted["report"]["feature_importance_method"] = save_importance(
        fitted["pipelines"][winner], winner, figures / f"{task}_feature_importance.png"
    )


def results_markdown(report: dict) -> str:
    """Render the same measured scores as JSON in a concise, rounded table."""
    lines = [
        "# NSL-KDD results", "",
        "Figures and scores use the official 22,544-row test set. Models were selected by",
        "validation F1 before test scoring. Binary precision, recall and F1 refer to Attack.",
        "The five-class task averages these metrics equally across the five classes.",
        "This table rounds to four decimals. See [metrics.json](metrics.json) for all saved",
        "scores, per-class support, confusion matrices and the deployed cascade's test results.",
    ]
    for task, values in report["tasks"].items():
        binary = task == "binary"
        columns = ["Accuracy", "Precision", "Recall", "F1"]
        keys = ["accuracy", "precision", "recall", "f1"]
        if binary:
            columns.append("ROC-AUC")
            keys.append("roc_auc")
        header = ["Model", "Validation F1", *[f"Test {column}" for column in columns]]
        lines.extend([
            "", f"## {'Binary' if binary else 'Five-class'} classification", "",
            f"Selected on validation F1 as **{values['selected_model']}**.", "",
            "| " + " | ".join(header) + " |",
            "| " + " | ".join(["---"] * len(header)) + " |",
        ])
        for name, metrics in values["test"].items():
            values_to_print = [values["validation"][name]["f1"], *[metrics[key] for key in keys]]
            lines.append(f"| {name} | " + " | ".join(f"{value:.4f}" for value in values_to_print) + " |")
    cascade = report["deployed_cascade_test"]
    lines.extend([
        "", "## Dashboard cascade", "",
        "The binary decision gates the category displayed by the app. Its five-category",
        f"test accuracy is {cascade['accuracy']:.4f} and macro F1 is {cascade['f1']:.4f}.",
        "See the standalone results above for performance of the five-class model by itself.", "",
    ])
    lines.extend([
        "## Binary attack thresholds on validation data", "",
        f"Based on {report['split']['validation']['rows']:,} held-out training records. "
        "The 0.50 row uses the deployed decision rule (ties go to Normal). "
        "Each lower cutoff counts attack scores strictly above that cutoff. "
        "Additional counts are relative to the deployed rule.", "",
        "| Cutoff | Missed attacks | False alerts | Additional attacks detected | Additional false alerts | Extra false alerts per additional attack |",
        "| --- | --- | --- | --- | --- | --- |",
    ])
    for row in report["validation_attack_thresholds"]:
        ratio = row["false_alerts_per_additional_attack"]
        cost = "—" if ratio is None else f"{ratio:.2f}"
        lines.append(f"| {row['threshold']:.2f} | {row['missed_attacks']} | {row['false_alerts']} "
                     f"| {row['additional_attacks']} | {row['additional_false_alerts']} | {cost} |")
    return "\n".join(lines) + "\n"


def train() -> None:
    """Protect benchmark provenance, select both winners, then score the official test file."""
    for filename, checksum in FILES.items():
        path = RAW / filename
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != checksum:
            raise SystemExit(f"Missing or changed {path}. Run python -m ml.download or see data/README.md.")

    all_x, all_y = load_nsl_kdd(RAW / "KDDTrain+.txt")
    fit_x, val_x, fit_categories, val_categories = train_test_split(
        all_x, all_y, test_size=0.20, random_state=SEED, stratify=all_y
    )
    task_classes = {"binary": BINARY_CLASSES, "multiclass": CATEGORIES}
    tasks, models = {}, {}
    for task, classes in task_classes.items():
        fit_y = encode_labels(fit_categories, classes)
        val_y = encode_labels(val_categories, classes)
        pipelines, validation = fit_candidates(task, fit_x, fit_y, val_x, val_y, classes)
        winner = max(validation, key=lambda name: validation[name]["f1"])
        models[task] = pipelines[winner]
        tasks[task] = {
            "pipelines": pipelines,
            "report": {"class_order": classes, "selected_model": winner, "validation": validation},
        }

    print("Winners selected. Evaluating the official test set.", flush=True)
    test_x, test_categories = load_nsl_kdd(RAW / "KDDTest+.txt")
    figures = DOCS / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    for task, classes in task_classes.items():
        evaluate_task(task, tasks[task], test_x, encode_labels(test_categories, classes), classes, figures)

    served = predict_connections(models, test_x)
    cascade = score_predictions(
        encode_labels(test_categories, CATEGORIES), None, CATEGORIES,
        predictions=encode_labels(served["category"], CATEGORIES),
    )
    # Use a small, deterministic, labeled-by-provenance sample for the upload demo.
    demo_indices = [
        served.index[served["category"].eq(category) & test_categories.eq(category)][0]
        for category in CATEGORIES
        if (served["category"].eq(category) & test_categories.eq(category)).any()
    ]
    test_x.loc[demo_indices].to_csv(ROOT / "data" / "demo_upload.csv", index=False)

    versions = {"Python": python_version(), "SQLite": sqlite_version}
    for package in ["fastapi", "uvicorn", "SQLAlchemy", "pandas", "numpy", "scikit-learn",
                    "joblib", "matplotlib", "pytest"]:
        versions[package] = version(package)
    if "XGBoost" in tasks["binary"]["pipelines"]:
        import xgboost

        versions["XGBoost"] = xgboost.__version__
    report = {
        "dataset": "NSL-KDD",
        "sha256": FILES,
        "seed": SEED,
        "feature_count": len(FEATURES),
        "split": {
            name: {"rows": len(labels), "category_counts": {
                category: int(labels.eq(category).sum()) for category in CATEGORIES
            }}
            for name, labels in [
                ("fit", fit_categories), ("validation", val_categories), ("test", test_categories)
            ]
        },
        "versions": versions,
        "tasks": {task: fitted["report"] for task, fitted in tasks.items()},
        "deployed_cascade_test": cascade,
        "validation_attack_thresholds": compare_attack_thresholds(
            encode_labels(val_categories, BINARY_CLASSES), models["binary"].predict_proba(val_x)
        ),
        "demo_upload_test_rows_one_based": [int(index) + 1 for index in demo_indices],
    }
    DOCS.joinpath("metrics.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    DOCS.joinpath("results.md").write_text(results_markdown(report), encoding="utf-8")

    ARTIFACT.parent.mkdir(parents=True, exist_ok=True)
    temporary = ARTIFACT.with_suffix(".tmp")
    joblib.dump({
        "models": models,
        "selected": {task: value["report"]["selected_model"] for task, value in tasks.items()},
    }, temporary, compress=3)
    temporary.replace(ARTIFACT)
    print(f"Saved {ARTIFACT.relative_to(ROOT)} and reports under docs/", flush=True)


if __name__ == "__main__":
    with threadpool_limits(limits=3):
        train()
