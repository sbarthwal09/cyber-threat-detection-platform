"""Environment settings shared by FastAPI and the local entry point."""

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


def load_settings() -> Settings:
    """Use process variables first so hosted platforms can inject PORT and secrets."""
    values = dotenv_values(ROOT / ".env") | dict(os.environ)
    defaults = Settings()
    return Settings(
        host=values.get("HOST") or defaults.host,
        port=int(values.get("PORT") or defaults.port),
        database_url=values.get("DATABASE_URL") or defaults.database_url,
        model_path=ROOT / (values.get("MODEL_PATH") or defaults.model_path),
        test_data_path=ROOT / (values.get("TEST_DATA_PATH") or defaults.test_data_path),
        download_replay_data=(values.get("DOWNLOAD_REPLAY_DATA") or "").lower() in {"1", "true", "yes"},
        allowed_origins=tuple(
            origin.strip() for origin in (values.get("ALLOWED_ORIGINS") or "").split(",")
            if origin.strip()
        ),
        debug=(values.get("DEBUG") or "").lower() in {"1", "true", "yes"},
        reset_password=values.get("RESET_ADMIN_PASSWORD") or "",
    )
