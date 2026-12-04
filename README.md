# Cyber Threat Detection Platform

A network intrusion detection minor project by **CSE4-G11, Uttaranchal University**. The platform classifies NSL-KDD connection records, shows predictions and alerts in a browser, and replays held-out examples at presentation speed. The dashboard has live replay controls, a searchable alert history, CSV upload, model performance and an About page.

## Setup

From the repository root, with Python 3.11 installed:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m ml.download
python -m pytest -q
```

On Windows PowerShell, create the environment with `py -3.11 -m venv .venv` and activate it with `.\.venv\Scripts\Activate.ps1`. Run the remaining commands with `python`. The repository includes the trained model and a sample CSV. [Data sources, manual download paths and citations](data/README.md)

## Run the app

```bash
python -m backend
```

Open [the dashboard](http://127.0.0.1:3000/) and [interactive API docs](http://127.0.0.1:3000/docs). FastAPI serves the page and vendored Chart.js, so the browser can work offline. The defaults work without an environment file. Copy `.env.example` to `.env` to configure the host, port, data paths, CORS, debug logging or optional reset password. The app uses one Uvicorn worker and creates its SQLite tables at startup.

## Reproduce the ML results

```bash
python -m ml.download
python -m ml.train
python -m pytest -q
```

The training command verifies both NSL-KDD files, stratifies the official training file into fit and validation sets, and selects each task's model by validation F1. It then measures all models on the official test file and regenerates the JSON, results table, plots, model bundle, and upload sample. Restart the server after training to load the new bundle. Use the repo-generated joblib artifact with the pinned packages. The bundled model is ready for the demo. [Measured results](docs/results.md)

## Faculty demo

1. Open **Overview**. Use **Start**, then **Pause**, **Resume** and the speed selector. Point out the KPI cards, three charts, progress and live threat feed.
2. Open an alert from the feed and explain its class scores, severity and connection fields.
3. Under **CSV upload**, download the demo CSV, choose it and click **Analyse records**. The saved sample includes one correctly categorised benchmark example per displayed class.
4. In **Alerts**, apply filters or search, sort by confidence or severity, and use **Export CSV** to download all matching alerts.
5. Open **Model performance**. Compare binary and five-class metrics, review the figures, and discuss why the rare classes are missed. Edit the team names in `frontend/team.json` for the **About** page.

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
| Model missing or incompatible | Install the pinned Python 3.11 dependencies, run `python -m ml.train`, and restart Uvicorn. On macOS, if XGBoost reports a missing OpenMP runtime, install `libomp` with Homebrew and retry. |
| Replay unavailable | Run `python -m ml.download` and restart. Verify `TEST_DATA_PATH` if you changed it. |
| Upload returns 422 | Start from the demo CSV header. Check missing fields, unexpected fields, and invalid numbers. |
| Port 3000 already in use | Set `PORT=3001` in `.env`, then run `python -m backend`. |
| Need an offline demo | Install dependencies and obtain both datasets before disconnecting. The server, the model, the data and Chart.js then run locally. |

[Learning guide](docs/LEARNING_GUIDE.md) · [File guide](docs/FILE_GUIDE.md) · [Project facts and viva questions](docs/PROJECT_FACTS.md) · [Exact benchmark metrics](docs/metrics.json)


## Deploy

Build and run the Docker image or deploy it to Render or Railway. The runtime image includes the trained model and figures. Set `DOWNLOAD_REPLAY_DATA=true` to fetch the official test file on startup, or mount it yourself. The app exposes `/health` for deployment checks. [Deployment guide](docs/DEPLOYMENT.md)

[UI guide for the viva](docs/UI_GUIDE.md)
