# File guide

Start with the README. Follow one row from `ml/data.py` through `ml/preprocess.py` and `ml/train.py`, then from `backend/main.py` through `ml/predict.py` and `backend/db.py`.

## Repository setup

- **`README.md`** Explains local setup, replay, alert investigation, severity rules, and the demo flow. It points to the UI, dataset and deployment guides.
- **`requirements.txt`** Pins the server, model, and testing dependencies. The Dockerfile installs the serving section so training plots and test tools stay out of the deployment image.
- **`.env.example`** Lists the launch and deployment settings for network binding, SQLite, model and test paths, opt-in replay downloads, browser origins, debug logging, and the optional reset password.
- **`.gitignore`** keeps virtual environments, caches, secrets, local databases, and raw downloads out of Git. The checked-in model, sample CSV, reports, and figures travel with the source.
- **`pytest.ini`** tells pytest to look in `tests/` so workspace scratch files and packages are outside its discovery scope.

- **`Dockerfile`** builds the one-process inference image from pinned runtime packages, the saved models, and local assets. It uses a dedicated runtime user and probes `/health`.
- **`.dockerignore`** allowlists build inputs. The raw dataset, local virtual environment, database, Git folder, and scratch files stay outside the image.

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
- **`ml/predict.py`** combines saved probability outputs into the binary decision, attack category, and confidence fields. Both the benchmark cascade evaluation and the live app call it.

## Backend

- **`backend/__init__.py`** marks the backend directory as a Python package so Uvicorn and the tests can import the FastAPI app.
- **`backend/main.py`** Defines the legacy API and shared FastAPI lifecycle. It loads the saved model, opens SQLite, wires alerts and replay, serves the UI and evaluation assets, and controls readiness and data clearing.
- **`backend/csv_input.py`** reads UTF-8 CSV text, checks the headers and record width, applies the row limit, and hands the records to the same cleaning function used for the benchmark.
- **`backend/db.py`** Defines the SQLite tables, severity rules and shared queries. Its additive alert-context table preserves the scores and fields behind new alerts, and grouped writes keep those details with the prediction.
- **`backend/replay.py`** Owns playback state, speed, and the current test-row position. It runs inference off the event loop and finishes in-flight writes before pausing, stopping or resetting.

- **`backend/__main__.py`** starts Uvicorn from the environment settings and configures application logs. The launcher uses one worker so replay has one owner.
- **`backend/alert_views.py`** serves the searchable, paginated alert list, full alert details, and streamed CSV exports. The table and CSV reuse the same filters and sort order.
- **`backend/config.py`** reads environment variables and optional `.env` defaults for paths, host, port, origins and reset controls.
- **`backend/limits.py`** bounds the incoming request body before multipart parsing. The separate CSV validator still enforces the exact file and record limits.
- **`backend/replay_data.py`** optionally downloads the pinned test split to a writable location during startup and verifies the checksum before saving it.
- **`backend/scoring.py`** records the same class probabilities used by the original prediction function and passes them to SQLite with input fields for attack records.

## Frontend

- **`frontend/index.html`** Holds the five page sections, accessible form controls, progress bar, chart canvases, drawers and the confirmation dialog. One FastAPI response delivers the UI.
- **`frontend/styles.css`** Defines the shared design tokens, themes, responsive grids, badges, animations, focus indicators, loading skeletons, and print rules.
- **`frontend/js/app.js`** Shows views based on the URL fragment, stores the theme, polls the APIs, animates totals, and runs replay, upload, and clear-data actions.
- **`frontend/js/alerts.js`** renders and updates the feed, filtered table and detail drawer, and downloads the filtered CSV.
- **`frontend/js/charts.js`** converts live statistics to Chart.js charts and accessible summaries, and uses the app's theme colours.
- **`frontend/js/reports.js`** presents the real benchmark table and figures and populates the About page from the committed report and team settings.
- **`frontend/team.json`** lists the editable placeholder names shown on About.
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

- **`docs/guides/DEPLOYMENT.md`** walks through Docker, Render and Railway setup, runtime configuration, verification and persistence limits.
- **`docs/guides/UI_GUIDE.md`** explains the five views, their data sources and replay and alert behaviour in plain language for the viva.

## Tests

- **`tests/test_preprocessing.py`** uses small synthetic fixtures to check field cleaning, unexpected category levels, numeric validation, and label handling. The fixtures feed only tests.
- **`tests/test_api.py`** Runs the saved pipelines with temporary SQLite files. It covers the original APIs, alert detail, pagination and export, control actions, the health and benchmark routes, reset permissions, request size and the replay download check.
