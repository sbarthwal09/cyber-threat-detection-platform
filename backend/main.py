"""Serve the dashboard, batch prediction, and single-process test-set replay."""

import logging
import secrets
from contextlib import asynccontextmanager
from pathlib import Path
from threading import Lock
from typing import Annotated, Literal
from urllib.parse import urlsplit

import joblib
from fastapi import FastAPI, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import AwareDatetime, BaseModel, Field
from sqlalchemy import text

from backend.alert_views import MAX_PAGE
from backend.alert_views import router as alerts_router
from backend.config import ROOT, load_settings
from backend.csv_input import MAX_UPLOAD_BYTES, MAX_UPLOAD_ROWS, parse_csv
from backend.db import clear_predictions, dashboard_stats, list_alerts, open_db, save_predictions
from backend.limits import RequestSizeLimit
from backend.replay import REPLAY_COUNTS, SPEEDS, Replay
from backend.replay_data import prepare_replay_file
from backend.scoring import score_with_details
from backend.security import SecurityHeaders, UploadRateLimiter
from ml.data import load_nsl_kdd

LOGGER = logging.getLogger(__name__)
LOOPBACK = {"127.0.0.1", "::1", "localhost"}


class ReplayRequest(BaseModel):
    """Use a bounded prefix of the test file for a timed demo."""

    count: int = Field(default=24, ge=1, le=200)
    speed: Literal[1, 2, 4] | None = None


class SpeedRequest(BaseModel):
    speed: Literal[1, 2, 4]


class ClearRequest(BaseModel):
    confirm: Literal[True]
    password: str = Field(default="", max_length=1024)


def load_bundle(path: Path) -> dict | None:
    """Load a trusted bundle once, rejecting malformed files before routes use them."""
    if not path.is_file():
        return None
    try:
        bundle = joblib.load(path)
    except Exception:
        LOGGER.exception("Could not read the model bundle at %s", path)
        return None
    models = bundle.get("models") if isinstance(bundle, dict) else None
    selected = bundle.get("selected") if isinstance(bundle, dict) else None
    if not isinstance(models, dict) or not {"binary", "multiclass"}.issubset(models):
        LOGGER.error("The model bundle at %s is missing one or both pipelines.", path)
        return None
    if not all(hasattr(model, "predict_proba") for model in models.values()):
        LOGGER.error("The model bundle at %s contains an object without predict_proba.", path)
        return None
    if not isinstance(selected, dict) or set(selected) != {"binary", "multiclass"}:
        LOGGER.error("The model bundle at %s is missing its selected-model names.", path)
        return None
    return bundle


def reset_mode(request: Request, password: str) -> str:
    if password:
        return "password"
    if request.client and request.client.host in LOOPBACK and request.url.hostname in LOOPBACK:
        return "local"
    return "disabled"


def create_app(
    *, database_url: str | None = None, model_path: Path | None = None,
    test_data_path: Path | None = None, replay_interval: float | None = None,
    replay_count: int | None = None, upload_rate_limit: int | None = None,
) -> FastAPI:
    """Create an app with overridable paths and control limits for local configuration and tests."""
    config = load_settings()
    db_url = database_url or config.database_url
    artifact = model_path or config.model_path
    test_file = test_data_path or config.test_data_path
    interval = config.replay_interval if replay_interval is None else float(replay_interval)
    count = config.replay_count if replay_count is None else int(replay_count)
    upload_limit = config.upload_rate_limit if upload_rate_limit is None else int(upload_rate_limit)
    if interval <= 0:
        raise ValueError("The replay interval must be positive.")
    if not 1 <= count <= 200:
        raise ValueError("The replay count must be between 1 and 200.")
    if upload_limit < 0:
        raise ValueError("The upload rate limit must be zero or positive.")

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        bundle = load_bundle(artifact)
        if bundle is None:
            LOGGER.warning("Model missing or invalid. Run python -m ml.train.")
        rows = None
        if bundle:
            try:
                prepare_replay_file(test_file, config.download_replay_data)
                if test_file.is_file():
                    rows = load_nsl_kdd(test_file)[0]
            except (OSError, ValueError):
                LOGGER.exception("Replay file is unavailable. CSV prediction is still ready.")
        engine, sessions = open_db(db_url, ROOT)
        write_lock = Lock()
        LOGGER.info("Loaded model=%s, replay=%s", bool(bundle), rows is not None)

        def record(features, source: str) -> list[dict]:
            decisions, details = score_with_details(bundle["models"], features)
            with write_lock:
                return save_predictions(sessions, decisions, source, details)

        def clear() -> dict:
            with write_lock:
                return clear_predictions(sessions)

        app.state.bundle = bundle
        app.state.sessions = sessions
        app.state.record = record
        app.state.clear = clear
        app.state.replay = Replay(record, rows, interval)
        try:
            yield
        finally:
            await app.state.replay.stop()
            engine.dispose()

    app = FastAPI(title="Cyber Threat Detection Platform", lifespan=lifespan, debug=config.debug)
    app.add_middleware(RequestSizeLimit)
    if config.allowed_origins:
        app.add_middleware(
            CORSMiddleware, allow_origins=config.allowed_origins,
            allow_methods=["GET", "POST"], allow_headers=["Content-Type"],
        )
    app.add_middleware(UploadRateLimiter, limit_per_minute=upload_limit)
    app.add_middleware(SecurityHeaders)
    app.mount("/static", StaticFiles(directory=ROOT / "frontend"), name="static")
    app.mount("/figures", StaticFiles(directory=ROOT / "docs" / "figures"), name="figures")
    app.include_router(alerts_router)

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, error: Exception):
        LOGGER.error("Unhandled request failure for %s", request.url.path, exc_info=error)
        return JSONResponse({"detail": "The server could not complete the request. Please try again."}, 500)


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

    @app.get("/health")
    def readiness(request: Request):
        """Readiness for container hosts. CSV inference works without replay data."""
        checks = health(request)
        try:
            with request.app.state.sessions() as db:
                db.execute(text("SELECT 1"))
        except Exception:
            LOGGER.exception("Database health check failed")
            return JSONResponse({"status": "database_unavailable"}, 503)
        return JSONResponse(checks, 200 if checks["model_ready"] else 503)

    @app.get("/api/metrics")
    def metrics():
        """Serve the committed evaluation directly so the UI uses the measured results."""
        path = ROOT / "docs" / "metrics.json"
        if not path.is_file():
            raise HTTPException(404, "The saved evaluation report is unavailable.")
        return FileResponse(path, media_type="application/json")

    @app.get("/api/ui")
    def ui_config(request: Request) -> dict:
        """Expose control settings and limits without exposing the admin secret."""
        return {
            "reset_mode": reset_mode(request, config.reset_password),
            "replay_count": count, "replay_interval": interval,
            "replay_counts": sorted({*REPLAY_COUNTS, count}),
            "replay_speeds": SPEEDS, "upload_bytes": MAX_UPLOAD_BYTES,
            "upload_rows": MAX_UPLOAD_ROWS, "upload_rate_limit": upload_limit,
            "alert_page_max": MAX_PAGE,
        }

    @app.post("/api/data/clear")
    async def clear_data(request: Request, body: ClearRequest) -> dict:
        """Clear observations after explicit confirmation from the same site."""
        origin = request.headers.get("origin")
        if origin and urlsplit(origin).netloc != request.url.netloc:
            raise HTTPException(403, "Open the dashboard to clear its data.")
        mode = reset_mode(request, config.reset_password)
        if mode == "disabled":
            raise HTTPException(403, "Data clearing is disabled on this host.")
        if mode == "password" and not secrets.compare_digest(
            body.password.encode(), config.reset_password.encode()
        ):
            raise HTTPException(403, "The admin password is incorrect.")
        cleared = {}

        def clear():
            cleared.update(request.app.state.clear())

        await request.app.state.replay.reset(clear)
        LOGGER.info("Cleared %s predictions and %s alerts", cleared["predictions"], cleared["alerts"])
        return cleared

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
            return await replay.start(options.count, options.speed)
        except RuntimeError as error:
            raise HTTPException(409, str(error)) from error
        except ValueError as error:
            raise HTTPException(503, "Download NSL-KDD, train the models, and restart.") from error

    @app.post("/api/replay/stop")
    async def stop_replay(request: Request) -> dict:
        """Stop the demonstration and retain completed predictions."""
        return await request.app.state.replay.stop()

    @app.post("/api/replay/pause")
    async def pause_replay(request: Request) -> dict:
        return await request.app.state.replay.pause()

    @app.post("/api/replay/reset")
    async def reset_replay(request: Request) -> dict:
        return await request.app.state.replay.reset()

    @app.post("/api/replay/speed")
    async def replay_speed(request: Request, options: SpeedRequest) -> dict:
        return await request.app.state.replay.set_speed(options.speed)

    return app


app = create_app()
