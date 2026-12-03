"""Exercise the real saved pipelines through FastAPI with a temporary SQLite file."""

import csv
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.main import create_app

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "data" / "demo_upload.csv"


@pytest.fixture
def client(tmp_path):
    """Use two benchmark feature rows for replay without requiring a raw dataset download."""
    replay = tmp_path / "replay.txt"
    with DEMO.open(newline="", encoding="utf-8") as handle:
        normal, attack, *_ = list(csv.reader(handle))[1:]
    with replay.open("w", newline="", encoding="utf-8") as handle:
        csv.writer(handle).writerows([normal + ["normal", 0], attack + ["neptune", 0]])
    app = create_app(database_url=f"sqlite:///{tmp_path / 'test.sqlite3'}", test_data_path=replay)
    with TestClient(app) as test_client:
        yield test_client


def submit(client, payload):
    return client.post("/api/predict/csv", files={"file": ("records.csv", payload, "text/csv")})


def test_health_and_demo_download(client):
    assert client.get("/").status_code == 200
    assert client.get("/api/health").json()["replay_ready"]
    assert client.get("/api/demo.csv").content == DEMO.read_bytes()


def test_upload_creates_predictions_and_filterable_alerts(client):
    response = submit(client, DEMO.read_bytes())
    assert response.status_code == 200
    rows = response.json()["predictions"]
    stats = client.get("/api/stats").json()
    assert stats["total"] == len(rows)
    assert stats["normal"] > 0
    assert stats["normal"] + stats["attacks"] == stats["total"]
    assert sum(stats["attack_categories"].values()) == stats["attacks"]
    assert sum(stats["severity"].values()) == stats["attacks"]
    assert all(0 <= row["confidence"] <= 1 for row in rows)

    alerts = client.get("/api/alerts").json()
    assert len(alerts) == stats["attacks"]
    assert sum(bin["count"] for bin in stats["alerts_over_time"]) == len(alerts)
    high = client.get("/api/alerts", params={"severity": "High", "category": "R2L"}).json()
    assert high == [a for a in alerts if a["severity"] == "High" and a["category"] == "R2L"]
    future = datetime.now(UTC) + timedelta(days=1)
    assert client.get("/api/alerts", params={"since": future.isoformat()}).json() == []
    assert client.get("/api/alerts", params={"since": future.isoformat(), "until": alerts[0]["created_at"]}).status_code == 422


def test_invalid_csv_never_stores_partial_batch(client):
    payload = DEMO.read_bytes() + b"missing,columns\n"
    response = submit(client, payload)
    assert response.status_code == 422
    assert "wrong number" in response.json()["detail"]
    assert client.get("/api/stats").json()["total"] == 0


def test_replay_start_conflict_and_stop(client):
    assert client.post("/api/replay/start", json={"count": 2}).json()["phase"] == "running"
    assert client.post("/api/replay/start", json={"count": 2}).status_code == 409
    deadline = time.monotonic() + 3
    while client.get("/api/replay").json()["processed"] == 0 and time.monotonic() < deadline:
        time.sleep(0.02)
    result = client.post("/api/replay/stop").json()
    assert result["phase"] == "stopped"
    assert result["processed"] == 1
    assert client.get("/api/stats").json()["total"] == 1


def test_missing_model_returns_actionable_status(tmp_path):
    app = create_app(
        database_url=f"sqlite:///{tmp_path / 'empty.sqlite3'}",
        model_path=tmp_path / "absent.joblib",
    )
    with TestClient(app) as client:
        assert client.get("/api/health").json()["status"] == "setup_required"
        assert submit(client, b"").status_code == 503
        assert client.post("/api/replay/start", json={"count": 2}).status_code == 503
