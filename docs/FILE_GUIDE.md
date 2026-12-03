# File guide

Start with the README. Follow one row from `ml/data.py` through `ml/preprocess.py` and `ml/train.py`, then from `backend/main.py` through `ml/predict.py` and `backend/db.py`.

## Repository setup

- **`README.md`** gives the installation, training, launch, demo, and troubleshooting commands. It links to the data and teaching guides and describes the alert rules.
- **`requirements.txt`** pins the Python packages used to train the models, serve the dashboard, process files, and run tests. The XGBoost distribution is chosen for the operating system.
- **`.env.example`** lists the three configurable paths. Copy it to `.env` to change the SQLite database, joblib bundle, or replay file.
- **`.gitignore`** keeps virtual environments, caches, secrets, local databases, and raw downloads out of Git. The checked-in model, sample CSV, reports, and figures travel with the source.
- **`pytest.ini`** tells pytest to look in `tests/` so workspace scratch files and packages are outside its discovery scope.

## Data and models

- **`data/README.md`** records the NSL-KDD source, citations, expected row and column counts, pinned download links, and SHA-256 checksums. Start here if the downloader cannot reach the mirror.
- **`data/raw/KDDTrain+.txt`** is the downloaded, headerless NSL-KDD training file. The trainer divides its records into fit and validation subsets.
- **`data/raw/KDDTest+.txt`** is the downloaded, headerless official holdout. The trainer scores the locked models on it, and the replay route processes its rows in file order.
- **`data/demo_upload.csv`** contains the 41-column upload header and one correctly categorized test example per displayed class for this run. The CSV upload view offers it for download.
- **`data/predictions.sqlite3`** is the default runtime database, created when the app starts. It holds the `predictions` and `alerts` tables and persists between runs.
- **`artifacts/best_models.joblib`** contains the binary and five-class validation winners, their fitted preprocessing, and their model names. The FastAPI lifespan loads it once.

## Machine learning

- **`ml/__init__.py`** marks the machine-learning directory as a package so commands such as `python -m ml.train` can import the shared modules.
- **`ml/download.py`** gets the two dataset files from a pinned mirror, verifies SHA-256, and keeps verified files on repeat runs. The trainer uses the same paths and hashes.
- **`ml/data.py`** defines the feature order and the label-to-category mapping. It handles feature cleaning for training, replay, and CSV upload.
- **`ml/preprocess.py`** builds the scikit-learn transformer that one-hot encodes categories and standardizes numbers. Each model pipeline fits and retains a copy.
- **`ml/train.py`** splits data, computes balanced sample weights, trains each candidate for both tasks, selects by validation F1, and regenerates the project outputs.
- **`ml/evaluate.py`** computes classification scores and draws the confusion matrices, binary ROC curves, and grouped feature-importance charts from the fitted models and their predictions.
- **`ml/predict.py`** combines saved probability outputs into the binary decision, attack category, and confidence fields. Both the benchmark cascade evaluation and the live app call it.

## Backend

- **`backend/__init__.py`** marks the backend directory as a Python package so Uvicorn and the tests can import the FastAPI app.
- **`backend/main.py`** defines the FastAPI app, loads the bundle and replay rows at startup, and connects the routes to the prediction, database, and replay code. It also serves the frontend files.
- **`backend/csv_input.py`** reads UTF-8 CSV text, checks the headers and record width, applies the row limit, and hands the records to the same cleaning function used for the benchmark.
- **`backend/db.py`** defines the SQLite tables, timestamps, severity rules, transactional writes, totals, and filtered alert query. A predicted attack links one alert to its prediction.
- **`backend/replay.py`** manages the start, stop, and progress of a single replay. It sends one held-out row through the normal prediction path every 1.5 seconds.

## Frontend

- **`frontend/index.html`** defines the dashboard, upload form, replay buttons, chart canvases, and alert filters inside one semantically structured page.
- **`frontend/styles.css`** controls typography, spacing, charts, status colors, and responsive layout for desktop and mobile.
- **`frontend/app.js`** connects UI controls to the FastAPI routes. It polls for replay, stats, and alerts, updates charts, and prints the CSV prediction scores.
- **`frontend/vendor/chart.umd.js`** is the versioned Chart.js browser distribution. Serving it locally lets the dashboard draw its charts without a CDN. [Chart.js](https://www.chartjs.org/)
- **`frontend/vendor/chart.LICENSE.md`** contains the MIT license distributed with Chart.js and applies to the vendored browser library.

## Documentation and results

- **`docs/LEARNING_GUIDE.md`** introduces intrusion detection, the attack categories, the 41 features, the models, and evaluation through plain-language examples.
- **`docs/FILE_GUIDE.md`** describes the project files and shows which parts of the code pass data to one another.
- **`docs/PROJECT_FACTS.md`** records the architecture, real benchmark values, stack, endpoints, limitations, and 15 viva questions with answers.
- **`docs/results.md`** is the generated comparison table for both independent tasks and a summary of dashboard cascade performance.
- **`docs/metrics.json`** contains full-precision metrics, confusion matrices, per-class scores, split counts, dataset hashes, dependency versions, and held-out row numbers used by the sample CSV.
- **`docs/figures/binary_confusion_matrices.png`** shows each binary model's true and predicted labels, with counts overlaid on row-normalized colors.
- **`docs/figures/multiclass_confusion_matrices.png`** shows the true-vs-predicted counts for the five classes for each model, using the same coloring convention.
- **`docs/figures/binary_roc.png`** overlays the binary ROC curves to compare the ranking of attacks and normal rows across thresholds.
- **`docs/figures/binary_feature_importance.png`** displays the 15 most important original fields for the selected binary model, summing one-hot columns by original field.
- **`docs/figures/multiclass_feature_importance.png`** repeats the grouped top-15 view for the selected five-class model.

## Tests

- **`tests/test_preprocessing.py`** uses small synthetic fixtures to check field cleaning, unexpected category levels, numeric validation, and label handling. The fixtures feed only tests.
- **`tests/test_api.py`** runs the saved pipelines with temporary SQLite files and covers the UI entry point, CSV upload, alert filters, failure behavior, and replay control.
