"""Serve the dashboard, batch prediction, and single-process test-set replay."""

import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal

import joblib
from dotenv import dotenv_values
from fastapi import FastAPI, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import AwareDatetime, BaseModel, Field

from backend.csv_input import MAX_UPLOAD_BYTES, parse_csv
from backend.db import dashboard_stats, list_alerts, open_db, save_predictions
from backend.replay import Replay
from ml.data import load_nsl_kdd
from ml.predict import predict_connections

ROOT = Path(__file__).resolve().parents[1]
LOGGER = logging.getLogger(__name__)


class ReplayRequest(BaseModel):
    """Use a bounded prefix of the test file for a timed demo."""

    count: int = Field(default=24, ge=1, le=200)


def create_app(
    *, database_url: str | None = None, model_path: Path | None = None,
    test_data_path: Path | None = None,
) -> FastAPI:
    """Create an app with overridable data paths for local configuration and tests."""
    config = dotenv_values(ROOT / ".env") | dict(os.environ)
    db_url = database_url or config.get("DATABASE_URL") or "sqlite:///data/predictions.sqlite3"
    artifact = model_path or ROOT / (config.get("MODEL_PATH") or "artifacts/best_models.joblib")
    test_file = test_data_path or ROOT / (config.get("TEST_DATA_PATH") or "data/raw/KDDTest+.txt")

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        bundle = joblib.load(artifact) if artifact.is_file() else None
        if bundle is None:
            LOGGER.warning("Model missing. Run python -m ml.train.")
        rows = load_nsl_kdd(test_file)[0] if test_file.is_file() and bundle else None
        engine, sessions = open_db(db_url, ROOT)

        def record(features, source: str) -> list[dict]:
            decisions = predict_connections(bundle["models"], features)
            return save_predictions(sessions, decisions.to_dict(orient="records"), source)

        app.state.bundle = bundle
        app.state.sessions = sessions
        app.state.record = record
        app.state.replay = Replay(record, rows)
        try:
            yield
        finally:
            await app.state.replay.stop()
            engine.dispose()

    app = FastAPI(title="Cyber Threat Detection Platform", lifespan=lifespan)
    app.mount("/static", StaticFiles(directory=ROOT / "frontend"), name="static")

    @app.get("/", include_in_schema=False)
    def home():
        """Serve the single-page dashboard and its CSV upload view."""
        return FileResponse(ROOT / "frontend" / "index.html")

    @app.get("/api/health")
    def health(request: Request) -> dict:
        """Tell the dashboard whether the local model and replay data are ready."""
        bundle = request.app.state.bundle
        return {
            "status": "ok" if bundle else "setup_required",
            "model_ready": bundle is not None,
            "replay_ready": request.app.state.replay.rows is not None,
            "models": bundle["selected"] if bundle else {},
        }

    @app.get("/api/stats")
    def stats(request: Request) -> dict:
        """Return aggregate counts and the last ten one-minute alert bins."""
        with request.app.state.sessions() as db:
            # SQLite's default driver mode does not start a snapshot for SELECTs.
            db.connection().exec_driver_sql("BEGIN")
            return dashboard_stats(db)

    @app.get("/api/alerts")
    def alerts(
        request: Request, severity: Literal["Low", "Medium", "High"] | None = None,
        category: Literal["DoS", "Probe", "R2L", "U2R"] | None = None,
        since: AwareDatetime | None = None, until: AwareDatetime | None = None,
        limit: Annotated[int, Query(ge=1, le=200)] = 100,
    ) -> list[dict]:
        """Return recent matching alerts using inclusive, timezone-aware bounds."""
        if since and until and since > until:
            raise HTTPException(422, "The start time must precede the end time.")
        with request.app.state.sessions() as db:
            return list_alerts(db, severity, category, since, until, limit)

    @app.post("/api/predict/csv")
    def upload_csv(request: Request, file: UploadFile) -> dict:
        """Validate a whole batch before storing any predictions or alerts."""
        if request.app.state.bundle is None:
            raise HTTPException(503, "Run python -m ml.train and restart the server.")
        payload = file.file.read(MAX_UPLOAD_BYTES + 1)
        if len(payload) > MAX_UPLOAD_BYTES:
            raise HTTPException(413, "Upload a CSV file no larger than 2 MiB.")
        try:
            features = parse_csv(payload)
        except ValueError as error:
            raise HTTPException(422, str(error)) from error
        results = request.app.state.record(features, "upload")
        return {"count": len(results), "predictions": results}

    @app.get("/api/demo.csv")
    def demo_csv():
        """Offer the small sample generated by the training command."""
        return FileResponse(ROOT / "data" / "demo_upload.csv", filename="demo_upload.csv",
                            media_type="text/csv")

    @app.get("/api/replay")
    async def replay_status(request: Request) -> dict:
        """Read progress without advancing replay."""
        return request.app.state.replay.status()

    @app.post("/api/replay/start")
    async def start_replay(request: Request, options: ReplayRequest) -> dict:
        """Begin analyzing previously stored test rows at a fixed pace."""
        replay = request.app.state.replay
        try:
            return replay.start(options.count)
        except RuntimeError as error:
            raise HTTPException(409, str(error)) from error
        except ValueError as error:
            raise HTTPException(503, "Download NSL-KDD, train the models, and restart.") from error

    @app.post("/api/replay/stop")
    async def stop_replay(request: Request) -> dict:
        """Stop the demonstration and retain completed predictions."""
        return await request.app.state.replay.stop()

    return app


app = create_app()
