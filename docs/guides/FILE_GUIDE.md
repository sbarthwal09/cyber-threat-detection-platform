# File guide

Start with the README. Follow one row from `ml/data.py` through `ml/preprocess.py` and `ml/train.py`, then from `backend/main.py` through `ml/predict.py` and `backend/db.py`.

## Repository setup

- **`README.md`** Explains local setup, replay, alert investigation, severity rules, the demo flow, and screenshots. It points to the UI, dataset and deployment guides.
- **`requirements.txt`** Pins the runtime server, model, and inference dependencies. The Docker image installs only this file.
- **`requirements-dev.txt`** Adds training figures, API tests, and Ruff on top of the runtime pins.
- **`requirements.lock`** Is the resolved universal snapshot of the runtime pins for reproducible installs.
- **`.env.example`** Lists launch and deployment settings for network binding, SQLite, model and test paths, opt-in replay downloads, browser origins, debug logging, replay pace, upload limits, and the optional reset password.
- **`.gitignore`** keeps virtual environments, caches, secrets, local databases, and raw downloads out of Git. The checked-in model, sample CSV, reports, figures, and screenshots travel with the source.
- **`pyproject.toml`** Configures Ruff's Python target, line length, and lint rules.
- **`.editorconfig`** Keeps indentation and line endings consistent across editors.
- **`.github/workflows/ci.yml`** Lints and tests on Ubuntu and Windows with Python 3.11.
- **`pytest.ini`** tells pytest to look in `tests/` so workspace scratch files and packages are outside its discovery scope.
- **`run.ps1`** and **`run.sh`** start the app from a Python 3.11 environment whose scikit-learn version matches the saved model.
- **`Dockerfile`** builds the one-process inference image from the pinned runtime packages, the saved models, and local assets. It uses a dedicated runtime user and probes `/health`.
- **`docker-compose.yml`** runs the image with a named state volume and the replay download enabled.
- **`render.yaml`** and **`railway.json`** describe the same Docker deployment for those hosts.
- **`.dockerignore`** allowlists build inputs. The raw dataset, local virtual environment, database, Git folder, and scratch files stay outside the image.
- **`LICENSE`** and **`CITATION.cff`** record the MIT license and the NSL-KDD citation.

## Data and models

- **`data/README.md`** records the NSL-KDD source, citations, expected row and column counts, pinned download links, and SHA-256 checksums. Start here if the downloader cannot reach the mirror.
- **`data/raw/KDDTrain+.txt`** is the downloaded, headerless NSL-KDD training file. The trainer divides its records into fit and validation subsets.
- **`data/raw/KDDTest+.txt`** is the downloaded, headerless official holdout. The trainer scores the locked models on it, and the replay route processes its rows in file order.
- **`data/demo_upload.csv`** contains the 41-column upload header and one correctly categorized test example per displayed class for this run. The CSV upload view offers it for download.
- **`data/predictions.sqlite3`** is the default runtime database, created when the app starts. It holds the prediction, alert and context tables and persists between local runs.
- **`artifacts/best_models.joblib`** contains the binary and five-class validation winners, their fitted preprocessing, and their model names. The FastAPI lifespan loads it once.

## Machine learning

- **`ml/__init__.py`** marks the machine-learning directory as a package so commands such as `python -m ml.train` can import the shared modules.
- **`ml/download.py`** gets the two dataset files from a pinned mirror, verifies SHA-256, and keeps verified files on repeat runs. The trainer uses the same paths and hashes.
- **`ml/data.py`** defines the feature order and the label-to-category mapping. It handles feature cleaning for training, replay, and CSV upload.
- **`ml/preprocess.py`** builds the scikit-learn transformer that one-hot encodes categories and standardizes numbers. Each model pipeline fits and retains a copy.
- **`ml/train.py`** splits data, computes balanced sample weights, trains each candidate for both tasks, selects by validation F1, and regenerates the project outputs.
- **`ml/evaluate.py`** computes classification scores and draws the confusion matrices, binary ROC curves, and grouped feature-importance charts from the fitted models and their predictions.
- **`ml/calibrate.py`** measures Brier score and expected calibration error on the test split, fits isotonic calibrators on validation, and writes the reliability report without changing the deployed bundle.
- **`ml/stability.py`** refits the selected XGBoost settings across five stratified folds of the training file and records the spread of accuracy and F1.
- **`ml/predict.py`** combines saved probability outputs into the binary decision, attack category, and confidence fields. Both the benchmark cascade evaluation and the live app call it.

## Backend

- **`backend/__init__.py`** marks the backend directory as a Python package so Uvicorn and the tests can import the FastAPI app.
- **`backend/main.py`** Defines the legacy API and shared FastAPI lifecycle. It loads and validates the saved model, opens SQLite, wires alerts and replay, serves the UI and evaluation assets, and controls readiness and data clearing.
- **`backend/security.py`** Adds conservative response headers and an in-memory per-client upload limit.
- **`backend/csv_input.py`** reads UTF-8 CSV text, checks the headers and record width, applies the row limit, and hands the records to the same cleaning function used for the benchmark.
- **`backend/db.py`** Defines the SQLite tables, severity rules, and shared queries. Its additive alert-context table preserves the scores and fields behind new alerts, and grouped writes keep those details with the prediction. It also records a schema version and creates indexes that older databases lack.
- **`backend/replay.py`** Owns playback state, speed, pace, and the current test-row position. It runs inference off the event loop and finishes in-flight writes before pausing, stopping or resetting.
- **`backend/__main__.py`** starts Uvicorn from the environment settings and configures application logs. The launcher uses one worker so replay has one owner.
- **`backend/alert_views.py`** serves the searchable, paginated alert list, full alert details, and streamed CSV exports. The table and CSV reuse the same filters and sort order, and the export includes saved context fields.
- **`backend/config.py`** reads environment variables and optional `.env` defaults for paths, host, port, origins, replay pace, upload limits, and reset controls.
- **`backend/limits.py`** bounds the incoming request body before multipart parsing. The separate CSV validator still enforces the exact file and record limits.
- **`backend/replay_data.py`** optionally downloads the pinned test split to a writable location during startup and verifies the checksum before saving it.
- **`backend/scoring.py`** records the same class probabilities used by the original prediction function and passes them to SQLite with input fields for attack records.

## Frontend

- **`frontend/index.html`** Holds the five page sections, accessible form controls, progress bar, chart canvases, replay count, page-size selector, filter chips, drawers and the confirmation dialog. One FastAPI response delivers the UI.
- **`frontend/styles.css`** Defines the shared design tokens, themes, responsive grids, badges, animations, focus indicators, loading skeletons, chips, and print rules.
- **`frontend/js/theme.js`** Sets the stored or system theme before the stylesheet paints, so a light-mode visitor never sees a dark flash.
- **`frontend/js/app.js`** Shows views based on the URL fragment, stores the theme, polls the APIs (pausing when the tab is hidden), animates totals, and runs replay, upload, result download, and clear-data actions.
- **`frontend/js/alerts.js`** renders and updates the feed, filtered table, filter chips, page-size control, and deep-linkable detail drawer, and downloads the filtered CSV.
- **`frontend/js/charts.js`** converts live statistics to Chart.js charts and accessible summaries, uses the app's theme colours, and shows a fallback when Chart.js cannot load.
- **`frontend/js/reports.js`** presents the real benchmark table, per-class scores and figures, and populates the About page from the committed report, `/api/health`, and team settings.
- **`frontend/team.json`** lists the editable names shown on About.
- **`frontend/favicon.svg`** supplies the tab icon and matches the dashboard palette.
- **`frontend/js/ui.js`** shares small API, formatting, toast and DOM helpers across the page modules.
- **`frontend/vendor/chart.umd.js`** is the versioned Chart.js browser distribution. Serving it locally lets the dashboard draw its charts without a CDN. [Chart.js](https://www.chartjs.org/)
- **`frontend/vendor/chart.LICENSE.md`** contains the MIT license distributed with Chart.js and applies to the vendored browser library.

## Documentation and results

- **`docs/guides/LEARNING_GUIDE.md`** introduces intrusion detection, the attack categories, the 41 features, the models, and evaluation through plain-language examples.
- **`docs/guides/FILE_GUIDE.md`** describes the project files and shows which parts of the code pass data to one another.
- **`docs/guides/PROJECT_FACTS.md`** records the architecture, real benchmark values, stack, endpoints, limitations, and 15 viva questions with answers.
- **`docs/results.md`** is the generated comparison table for both independent tasks and a summary of dashboard cascade performance.
- **`docs/metrics.json`** contains full-precision metrics, confusion matrices, per-class scores, split counts, dataset hashes, dependency versions, and held-out row numbers used by the sample CSV.
- **`docs/figures/binary_confusion_matrices.png`** shows each binary model's true and predicted labels, with counts overlaid on row-normalized colors.
- **`docs/figures/multiclass_confusion_matrices.png`** shows the true-vs-predicted counts for the five classes for each model, using the same coloring convention.
- **`docs/figures/binary_roc.png`** overlays the binary ROC curves to compare the ranking of attacks and normal rows across thresholds.
- **`docs/figures/binary_feature_importance.png`** displays the 15 most important original fields for the selected binary model, summing one-hot columns by original field.
- **`docs/figures/multiclass_feature_importance.png`** repeats the grouped top-15 view for the selected five-class model.
- **`docs/figures/calibration.png`** plots raw and isotonic reliability curves for both tasks.

- **`docs/guides/DEPLOYMENT.md`** walks through Docker, Compose, Render and Railway setup, runtime configuration, verification and persistence limits.
- **`docs/guides/UI_GUIDE.md`** explains the five views, their data sources and replay and alert behaviour in plain language for the viva.
- **`docs/screenshots/`** holds the dashboard screenshots embedded in the README.
- **`docs/report/Cyber_Threat_Detection_Platform_Report.docx`** is the editable 29-page project report, and the matching `.pdf` is the print preview.
- **`docs/report/build_report.py`** rebuilds the report from the university synopsis template, the screenshots and the generated diagrams.
- **`docs/report/assets/make_diagrams.py`** regenerates the architecture and replay state diagrams in the same folder.
- **`docs/report/README.md`** documents report regeneration and the fields that need editing before submission.
- **`docs/calibration.md`** reports how well the displayed model scores match observed frequencies and how to interpret them.
- **`docs/figures/calibration.png`** plots the reliability comparison used by that report.
- **`docs/stability.md`** records the five-fold spread for the selected models.

## Tests

- **`tests/test_preprocessing.py`** uses small synthetic fixtures to check field cleaning, unexpected category levels, numeric validation, and label handling. The fixtures feed only tests.
- **`tests/test_api.py`** Runs the saved pipelines with temporary SQLite files. It covers the original APIs, alert detail, pagination, export context, schema indexes, control actions, deterministic replay timing, the health and benchmark routes, security headers, upload limits, malformed bundles, reset permissions, request size, CSV edge cases, settings validation, and the replay download check.
