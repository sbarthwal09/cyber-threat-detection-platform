# Cyber Threat Detection Platform

A network intrusion detection minor project by **CSE4-G11, Uttaranchal University**. The platform classifies NSL-KDD connection records, shows predictions and alerts in a browser, and replays held-out examples at presentation speed. The dashboard has live replay controls, a searchable alert history, CSV upload, model performance and an About page.

## Run locally

Run these commands from the repository root. The trained model and a sample CSV are included.

### Windows PowerShell

If you already set up the project, run `.\run.ps1`. The launcher checks `.venv311` first, then `.venv`, and selects an environment with the scikit-learn version required by the saved model.

For a fresh checkout, install Python 3.11 and run:

```powershell
python -m venv .venv311
.\.venv311\Scripts\python.exe -m pip install -r requirements.txt
.\run.ps1
```

### macOS and Linux

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m backend
```

### Try the dashboard

Open **CSV upload**, select `data/demo_upload.csv`, and click **Analyse records**. Open **Alerts** to inspect a flagged connection. Keep the server terminal open while using the dashboard and press Ctrl+C to stop it. [Local dashboard](http://127.0.0.1:3000/) · [Interactive API docs](http://127.0.0.1:3000/docs)

To enable replay on a fresh checkout, download the benchmark files and restart the server. On Windows, run `.\.venv311\Scripts\python.exe -m ml.download`. On macOS or Linux, run `python -m ml.download` in the activated environment. [Dataset sources and checksums](data/README.md)

FastAPI serves the page and bundled Chart.js locally. The app uses one Uvicorn worker and creates its SQLite tables at startup. To change the host, port, data paths, or optional reset password, copy `.env.example` to `.env` and edit the settings.

## Reproduce the ML results

Use the project environment for these commands. On Windows, substitute `.\.venv311\Scripts\python.exe` for `python`.

```bash
python -m ml.download
python -m ml.train
python -m pytest -q
```

The training command verifies both NSL-KDD files, stratifies the official training file into fit and validation sets, and selects each task's model by validation F1. It then measures all models on the official test file and regenerates the JSON, results table, plots, model bundle, and upload sample. Restart the server after training to load the new bundle. Use the repo-generated joblib artifact with the pinned packages. The bundled model is ready for the demo. [Measured results](docs/results.md)

## Faculty demo

1. Open **Overview**. Use **Start**, then **Pause**, **Resume** and the speed selector. Point out the KPI cards, three charts, progress and live threat feed.
2. Open an alert from the feed. **Attack confidence** is the binary model's score for Attack. **Category score** is the five-class model's score for the displayed attack type.
3. Under **CSV upload**, download the demo CSV, choose it and click **Analyse records**. The saved sample includes one correctly categorised benchmark example per displayed class.
4. In **Alerts**, search or filter, then sort by attack confidence or severity. Bookmark the URL to reopen the same filters, sort order, and page. **Export CSV** downloads all matching alerts.
5. In **Model performance**, compare binary and five-class test metrics. The binary view also shows a separate validation experiment. Across 25,195 validation records, lowering the cutoff from 0.50 to 0.40 detected four additional attacks and produced one additional false alert. The dashboard uses 0.50. [Threshold comparison](docs/results.md#binary-attack-thresholds-on-validation-data)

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
| Dataset download fails | Save both exact files from the manual links in [data/README.md](data/README.md). Keep the `+` in each filename and place them in `data/raw/`. |
| Startup fails with `_RemainderColsList` or a scikit-learn version warning | The bundled model requires scikit-learn 1.6.1. On Windows, start with `.\run.ps1`. If it finds no compatible environment, follow the Windows setup above. On macOS or Linux, install the pinned requirements in the Python 3.11 environment. |
| Model file missing | Restore `artifacts/best_models.joblib` from the repository or follow the training steps above. |
| XGBoost reports a missing OpenMP runtime on macOS | Install `libomp` with Homebrew and restart the server. |
| Replay unavailable | Run `python -m ml.download` and restart. Verify `TEST_DATA_PATH` if you changed it. |
| Upload returns 422 | Start from the demo CSV header. Check missing fields, unexpected fields, and invalid numbers. |
| Port 3000 already in use | Set `PORT=3001` in `.env`, restart with the launcher or backend command, and open [port 3001](http://127.0.0.1:3001/). |
| Need an offline demo | Install dependencies and obtain both datasets before disconnecting. The server, the model, the data and Chart.js then run locally. |

## Project layout

| Location | Contents |
| --- | --- |
| `backend/` | FastAPI routes, replay controls, and SQLite persistence |
| `frontend/` | Dashboard HTML and CSS, JavaScript modules in `js/`, and About page names in `team.json` |
| `ml/` | Dataset loading, preprocessing, training, evaluation, and prediction |
| `artifacts/` and `data/` | Trained model, demo CSV, downloaded datasets, and local database |
| `docs/` | Benchmark results, metrics, figures, and project guides in `guides/` |
| `tests/` | API and preprocessing tests |

[File guide](docs/guides/FILE_GUIDE.md) · [Learning guide](docs/guides/LEARNING_GUIDE.md) · [Project facts and viva questions](docs/guides/PROJECT_FACTS.md) · [Exact benchmark metrics](docs/metrics.json)

## Deploy

Build and run the Docker image or deploy it to Render or Railway. The runtime image includes the trained model and figures. Set `DOWNLOAD_REPLAY_DATA=true` to fetch the official test file on startup, or mount it yourself. The app exposes `/health` for deployment checks. [Deployment guide](docs/guides/DEPLOYMENT.md)

[UI guide for the viva](docs/guides/UI_GUIDE.md)
