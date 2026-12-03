# Cyber Threat Detection Platform

A network intrusion detection minor project by **CSE4-G11, Uttaranchal University**. The platform classifies NSL-KDD connection records, shows predictions and alerts in a browser, and replays held-out examples at presentation speed. The dashboard is a single HTML page with an Overview and a CSV upload view.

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
python -m uvicorn backend.main:app --host 127.0.0.1 --port 3000
```

Open [the dashboard](http://127.0.0.1:3000/) and [interactive API docs](http://127.0.0.1:3000/docs). FastAPI serves the page and vendored Chart.js, so the browser can work offline. The defaults work without an environment file. To change a path, copy `.env.example` to `.env` and edit the values. The app uses one Uvicorn worker and creates its SQLite tables at startup.

## Reproduce the ML results

```bash
python -m ml.download
python -m ml.train
python -m pytest -q
```

The training command verifies both NSL-KDD files, stratifies the official training file into fit and validation sets, and selects each task's model by validation F1. It then measures all models on the official test file and regenerates the JSON, results table, plots, model bundle, and upload sample. Restart the server after training to load the new bundle. Use the repo-generated joblib artifact with the pinned packages. [Measured results](docs/results.md)

## Faculty demo

1. Start the server and open the dashboard. Point out the **Models ready** indicator and the four totals.
2. Click **Start replay**. Watch 24 test-set records arrive one at a time, at 1.5-second intervals. Point out the totals, category chart, alert timeline, and new alerts. Click **Stop** or let replay complete.
3. Open **CSV upload** and use **Download demo CSV**. Choose the downloaded file and click **Analyze records**. The five example rows were selected from the held-out test file to illustrate the five displayed categories. Discuss the per-row confidence, then use the aggregate test scores when discussing performance.
4. Return to **Overview**. Filter severity to **High** and attack type to **R2L**. Use **From** and **Until** to demonstrate date/time filtering. Timestamps on the page use the browser's local time.
5. Open `docs/results.md` and `docs/figures/binary_confusion_matrices.png`. Explain false positives, missed attacks, and why the app uses the validation-selected model. Close with the U2R and R2L recalls and the limitations in the project facts.

Uploads store a prediction per row. The binary classifier controls the decision and the confidence shown for that decision. For an Attack, the category classifier supplies the highest-scoring attack type. The raw category score is shown for the displayed category. These scores come directly from the models.

| Predicted category | Severity |
| --- | --- |
| Probe | Low |
| DoS | Medium |
| R2L or U2R | High |
| Normal | No alert |

Repeat uploads and replays add new records to the database. For a fresh faculty demo, use a new SQLite path in `.env`, for example `DATABASE_URL=sqlite:///data/faculty-demo.sqlite3`.

## CSV format

Use UTF-8 and the 41 feature names on the first row of `data/demo_upload.csv`. Column order is flexible. Optional `label` and `difficulty` fields are ignored. Use finite, nonnegative numbers for numeric features, fractions between 0 and 1 for rate columns, and nonempty strings for `protocol_type`, `service`, and `flag`. Files are limited to 2 MiB and 5,000 records. If any row is invalid, the full batch is rejected.

## Troubleshooting

| Symptom | Action |
| --- | --- |
| Dataset download fails | Save both exact files from the manual links in [data/README.md](data/README.md). Keep the `+` in each filename and place them in `data/raw/`. |
| Model missing or incompatible | Install the pinned Python 3.11 dependencies, run `python -m ml.train`, and restart Uvicorn. On macOS, if XGBoost reports a missing OpenMP runtime, install `libomp` with Homebrew and retry. |
| Replay unavailable | Run `python -m ml.download` and restart. Verify `TEST_DATA_PATH` if you changed it. |
| Upload returns 422 | Start from the demo CSV header. Check missing fields, unexpected fields, and invalid numbers. |
| Port 3000 already in use | Launch Uvicorn with `--port 3001` and open that port. |
| Need an offline demo | Install dependencies and obtain both datasets before disconnecting. The server, the model, the data and Chart.js then run locally. |

[Learning guide](docs/LEARNING_GUIDE.md) · [File guide](docs/FILE_GUIDE.md) · [Project facts and viva questions](docs/PROJECT_FACTS.md) · [Exact benchmark metrics](docs/metrics.json)
