"""Environment settings shared by FastAPI and the local entry point."""

import math
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Settings:
    host: str = "127.0.0.1"
    port: int = 3000
    database_url: str = "sqlite:///data/predictions.sqlite3"
    model_path: Path = ROOT / "artifacts/best_models.joblib"
    test_data_path: Path = ROOT / "data/raw/KDDTest+.txt"
    download_replay_data: bool = False
    allowed_origins: tuple[str, ...] = ()
    debug: bool = False
    reset_password: str = ""
    replay_count: int = 24
    replay_interval: float = 1.5
    upload_rate_limit: int = 30


def _integer(values: dict[str, str], name: str, default: int) -> int:
    """Reject a mistyped numeric setting with a message that names the variable."""
    raw = values.get(name)
    if raw is None or str(raw).strip() == "":
        return default
    try:
        return int(str(raw).strip())
    except ValueError as error:
        raise ValueError(f"{name} must be an integer.") from error


def _number(values: dict[str, str], name: str, default: float) -> float:
    raw = values.get(name)
    if raw is None or str(raw).strip() == "":
        return default
    try:
        return float(str(raw).strip())
    except ValueError as error:
        raise ValueError(f"{name} must be a number.") from error


def _flag(values: dict[str, str], name: str) -> bool:
    return (values.get(name) or "").lower() in {"1", "true", "yes"}


def load_settings() -> Settings:
    """Use process variables first so hosted platforms can inject PORT and secrets."""
    values = dotenv_values(ROOT / ".env") | dict(os.environ)
    defaults = Settings()
    port = _integer(values, "PORT", defaults.port)
    replay_count = _integer(values, "REPLAY_COUNT", defaults.replay_count)
    replay_interval = _number(values, "REPLAY_INTERVAL_SECONDS", defaults.replay_interval)
    upload_rate_limit = _integer(values, "UPLOAD_RATE_LIMIT", defaults.upload_rate_limit)
    if not 1 <= port <= 65535:
        raise ValueError("PORT must be between 1 and 65535.")
    if not 1 <= replay_count <= 200:
        raise ValueError("REPLAY_COUNT must be between 1 and 200.")
    if not math.isfinite(replay_interval) or replay_interval <= 0:
        raise ValueError("REPLAY_INTERVAL_SECONDS must be a positive finite number.")
    if upload_rate_limit < 0:
        raise ValueError("UPLOAD_RATE_LIMIT must be zero or positive.")
    return Settings(
        host=values.get("HOST") or defaults.host,
        port=port,
        database_url=values.get("DATABASE_URL") or defaults.database_url,
        model_path=ROOT / (values.get("MODEL_PATH") or defaults.model_path),
        test_data_path=ROOT / (values.get("TEST_DATA_PATH") or defaults.test_data_path),
        download_replay_data=_flag(values, "DOWNLOAD_REPLAY_DATA"),
        allowed_origins=tuple(
            origin.strip() for origin in (values.get("ALLOWED_ORIGINS") or "").split(",")
            if origin.strip()
        ),
        debug=_flag(values, "DEBUG"),
        reset_password=values.get("RESET_ADMIN_PASSWORD") or "",
        replay_count=replay_count,
        replay_interval=replay_interval,
        upload_rate_limit=upload_rate_limit,
    )
