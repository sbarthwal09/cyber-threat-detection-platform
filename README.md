# Cyber Threat Detection Platform

A network intrusion detection minor project by **CSE4-G11, Uttaranchal University**. The platform classifies NSL-KDD connection records, shows predictions and alerts in a browser, and replays held-out examples at presentation speed. The dashboard has live replay controls, a searchable alert history, CSV upload, model performance and an About page.

![Dashboard overview](docs/screenshots/overview.png)

[Alerts](docs/screenshots/alerts.png) · [Alert detail](docs/screenshots/alert-detail.png) · [Model performance](docs/screenshots/performance.png) · [About](docs/screenshots/about.png) · [Project report](docs/report/Cyber_Threat_Detection_Platform_Report.docx) · [PDF](docs/report/Cyber_Threat_Detection_Platform_Report.pdf)

## Run locally

Run these commands from the repository root. The trained model and a sample CSV are included.

### Windows PowerShell

If you already set up the project, run `.\run.ps1`. The launcher checks `.venv311` first, then `.venv`, and selects an environment with the scikit-learn version required by the saved model.

For a fresh checkout, install Python 3.11 and run:

```powershell
python -m venv .venv311
.\.venv311\Scripts\python.exe -m pip install -r requirements-dev.txt
.\run.ps1
```

### macOS and Linux

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
./run.sh
```

`requirements.txt` installs only what the server needs; `requirements-dev.txt` adds training figures, tests, Ruff, and the report builder. [requirements.lock](requirements.lock) is the resolved universal snapshot for reproducible installs.

### Try the dashboard

Open **CSV upload**, select `data/demo_upload.csv`, and click **Analyse records**. Open **Alerts** to inspect a flagged connection. Keep the server terminal open while using the dashboard and press Ctrl+C to stop it. [Local dashboard](http://127.0.0.1:3000/) · [Interactive API docs](http://127.0.0.1:3000/docs)

To enable replay on a fresh checkout, download the benchmark files and restart the server. On Windows, run `.\.venv311\Scripts\python.exe -m ml.download`. On macOS or Linux, run `python -m ml.download` in the activated environment. [Dataset sources and checksums](data/README.md)

FastAPI serves the page and bundled Chart.js locally. The app uses one Uvicorn worker and creates its SQLite tables at startup. To change the host, port, replay pace, data paths, or optional reset password, copy `.env.example` to `.env` and edit the settings.

## Develop and check

```bash
python -m pytest -q   # API, preprocessing, and schema tests
ruff check .          # lint and import order
```

The CI workflow runs both commands on Ubuntu and Windows with Python 3.11. [Test suite](tests/)

## Project report

The compiled 29-page report is in [docs/report/](docs/report): [DOCX](docs/report/Cyber_Threat_Detection_Platform_Report.docx) for editing and [PDF](docs/report/Cyber_Threat_Detection_Platform_Report.pdf) for printing. It uses the university synopsis template, the dashboard screenshots and the measured results. Regeneration instructions and the fields that need editing before submission are in [docs/report/README.md](docs/report/README.md).


## Reproduce the ML results

Use the project environment for these commands. On Windows, substitute `.\.venv311\Scripts\python.exe` for `python`.

```bash
python -m ml.download
python -m ml.train
python -m ml.calibrate
python -m ml.stability
python -m pytest -q
```

The training command verifies both NSL-KDD files, stratifies the official training file into fit and validation sets, and selects each task's model by validation F1. It then measures all models on the official test file and regenerates the JSON, results table, plots, model bundle, and upload sample. `ml.calibrate` measures probability calibration without changing the bundle; `ml.stability` repeats five stratified folds for the selected models. Restart the server after training to load the new bundle. Use the repo-generated joblib artifact with the pinned packages. The bundled model is ready for the demo. [Measured results](docs/results.md) · [Calibration](docs/calibration.md) · [Stability](docs/stability.md)

## Faculty demo

1. Open **Overview**. Choose the number of replay rows and a speed, then use **Start**, **Pause**, **Resume** and **Stop**. Point out the KPI cards, three charts, progress, and live threat feed.
2. Open an alert from the feed. **Attack confidence** is the binary model's score for Attack. **Category score** is the five-class model's score for the displayed attack type. The drawer URL is bookmarkable.
3. Under **CSV upload**, download the demo CSV, choose it and click **Analyse records**. The summary reports attacks and normal rows, and **Download results CSV** saves the per-row scores.
4. In **Alerts**, search or filter. Active filters appear as removable chips. Choose 10, 25, or 50 rows per page, sort by attack confidence or severity, and bookmark the URL to reopen the same filters, sort order, and page. **Export CSV** downloads all matching alerts, including the saved protocol, service, flag, and both model scores.
5. In **Model performance**, compare binary and five-class test metrics and the selected model's per-class scores. The binary view also shows a separate validation experiment. Across 25,195 validation records, lowering the cutoff from 0.50 to 0.40 detected four additional attacks and produced one additional false alert. The dashboard uses 0.50. [Threshold comparison](docs/results.md#binary-attack-thresholds-on-validation-data)

Uploads store a prediction per row. The binary classifier controls the decision and the confidence shown for that decision. For an Attack, the category classifier supplies the highest-scoring attack type. The raw category score is shown for the displayed category. These scores come directly from the models.

| Predicted category | Severity |
| --- | --- |
| Probe | Low |
| DoS | Medium |
| R2L or U2R | High |
| Normal | No alert |

Repeat uploads and replays add records to the database. **Reset** rewinds the replay cursor and keeps history. **Clear all data** stops replay and clears history after confirmation. Localhost permits this action. Set `RESET_ADMIN_PASSWORD` to enable it on a hosted URL.

## CSV format

Use UTF-8 and the 41 feature names on the first row of `data/demo_upload.csv`. Column order is flexible. Optional `label` and `difficulty` fields are ignored. Use finite, nonnegative numbers for numeric features, fractions between 0 and 1 for rate columns, and nonempty strings for `protocol_type`, `service`, and `flag`. Files are limited to 2 MiB and 5,000 records. If any row is invalid, the full batch is rejected.

## Troubleshooting

| Symptom | Action |
| --- | --- |
| `_RemainderColsList` or a scikit-learn version warning | The bundled model requires scikit-learn 1.6.1. On Windows, start with `.\run.ps1`. If it finds no compatible environment, follow the Windows setup above. On macOS or Linux, install the pinned requirements in the Python 3.11 environment. |
| PowerShell refuses to run `run.ps1` because it is not digitally signed | Start it with `powershell -NoProfile -ExecutionPolicy Bypass -File .\run.ps1`, or set an execution policy for your user. |
| The wrong virtualenv starts | The project only supports Python 3.11 with scikit-learn 1.6.1. `run.ps1` and `run.sh` check the installed version and skip incompatible environments; remove an old `.venv` if it points at another Python. |
| Dataset download fails | Save both exact files from the manual links in [data/README.md](data/README.md). Keep the `+` in each filename and place them in `data/raw/`. |
| Model file missing or malformed | Restore `artifacts/best_models.joblib` from the repository or follow the training steps above. The app reports `setup_required` instead of crashing when the bundle cannot be read. |
| XGBoost reports a missing OpenMP runtime on macOS | Install `libomp` with Homebrew and restart the server. |
| Replay unavailable | Run `python -m ml.download` and restart. Verify `TEST_DATA_PATH` if you changed it. |
| Upload returns 422 | Start from the demo CSV header. Check missing fields, unexpected fields, and invalid numbers. |
| Upload returns 429 | The per-client upload limit was reached. Wait a minute or raise `UPLOAD_RATE_LIMIT` (0 disables it). |
| Port 3000 already in use | Set `PORT=3001` in `.env`, restart with the launcher or backend command, and open [port 3001](http://127.0.0.1:3001/). |
| Need an offline demo | Install dependencies and obtain both datasets before disconnecting. The server, the model, the data and Chart.js then run locally. |

## Project layout

| Location | Contents |
| --- | --- |
| `backend/` | FastAPI routes, replay controls, security headers, upload limits, and SQLite persistence |
| `frontend/` | Dashboard HTML and CSS, JavaScript modules in `js/`, vendored Chart.js, and About page names in `team.json` |
| `ml/` | Dataset loading, preprocessing, training, evaluation, calibration, and prediction |
| `artifacts/` and `data/` | Trained model, demo CSV, downloaded datasets, and local database |
| `docs/` | Benchmark results, metrics, figures, screenshots, guides in `guides/`, and the compiled project report in `report/` |
| `tests/` | API, preprocessing, configuration, and schema tests |
| `.github/` | CI workflow for linting and tests on Ubuntu and Windows |

[File guide](docs/guides/FILE_GUIDE.md) · [Learning guide](docs/guides/LEARNING_GUIDE.md) · [Project facts and viva questions](docs/guides/PROJECT_FACTS.md) · [Exact benchmark metrics](docs/metrics.json) · [Project report](docs/report/Cyber_Threat_Detection_Platform_Report.docx)

## Deploy

Build and run the Docker image directly or with Compose:

```bash
docker compose up --build
```

The image pins Python 3.11.18, installs only `requirements.txt`, runs as an unprivileged user, and exposes `/health` for deployment checks. [render.yaml](render.yaml) and [railway.json](railway.json) match the Docker setup. Set `DOWNLOAD_REPLAY_DATA=true` to fetch the official test file on startup, or mount it yourself. The server adds security headers and limits anonymous CSV uploads. [Deployment guide](docs/guides/DEPLOYMENT.md)

[UI guide for the viva](docs/guides/UI_GUIDE.md)

Released under the MIT License. Cite the project and the NSL-KDD dataset using [CITATION.cff](CITATION.cff).
