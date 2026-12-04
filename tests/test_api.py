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


def test_metrics_figures_readiness_and_ui_config(client):
    assert client.get("/health").status_code == 200
    metrics = ROOT / "docs" / "metrics.json"
    assert client.get("/api/metrics").content == metrics.read_bytes()
    picture = client.get("/figures/binary_confusion_matrices.png")
    assert picture.headers["content-type"] == "image/png"
    assert picture.content.startswith(b"\x89PNG")
    config = client.get("/api/ui").json()
    assert config["replay_speeds"] == [1, 2, 4]
    assert config["reset_mode"] == "disabled"


def test_alert_detail_page_and_export_share_the_same_data(client):
    upload = submit(client, DEMO.read_bytes()).json()
    page = client.get("/api/alerts/page", params={"size": 1, "sort": "severity", "order": "desc"}).json()
    assert page["total"] == 4 and len(page["items"]) == 1
    assert page["items"][0]["severity"] == "High"
    detail = client.get(f"/api/alerts/{page['items'][0]['id']}").json()
    assert detail["record"]["protocol_type"]
    sets = detail["probabilities"]
    assert set(sets["binary"]) == {"Normal", "Attack"}
    assert set(sets["multiclass"]) == {"Normal", "DoS", "Probe", "R2L", "U2R"}
    match = next(item for item in upload["predictions"] if item["id"] == detail["prediction_id"])
    assert detail["probabilities"]["multiclass"][detail["category"]] == match["category_score"]
    assert detail["severity_reason"]
    assert client.get("/api/alerts/9999").status_code == 404

    filters = {"severity": "High", "q": "CSV upload", "sort": "category", "order": "asc"}
    result = client.get("/api/alerts/page", params=filters).json()
    assert [alert["category"] for alert in result["items"]] == ["R2L", "U2R"]
    export = client.get("/api/alerts/export.csv", params=filters)
    assert export.status_code == 200
    assert "attachment" in export.headers["content-disposition"]
    assert [row["id"] for row in csv.DictReader(export.text.splitlines())] == [
        str(item["id"]) for item in result["items"]
    ]
    assert client.get("/api/alerts/page", params={"q": "not-a-service"}).json()["total"] == 0
    assert client.get("/api/alerts/page", params={"size": 101}).status_code == 422


def test_alert_detail_supports_older_rows(client):
    from sqlalchemy import delete
    from backend.db import AlertContext

    submit(client, DEMO.read_bytes())
    with client.app.state.sessions.begin() as db:
        db.execute(delete(AlertContext))
    alert = client.get("/api/alerts").json()[0]
    details = client.get(f"/api/alerts/{alert['id']}").json()
    assert details["record"] is None and details["probabilities"] is None
    assert details["category"] == alert["category"]


def test_pause_resume_speed_and_clear_replay_cursor(client):
    assert client.post("/api/replay/start", json={"count": 2, "speed": 1}).status_code == 200
    deadline = time.monotonic() + 3
    while client.get("/api/replay").json()["processed"] == 0 and time.monotonic() < deadline:
        time.sleep(0.02)
    assert client.post("/api/replay/pause").json() == {"phase": "paused", "processed": 1, "total": 2}
    assert client.post("/api/replay/speed", json={"speed": 4}).json() == {"speed": 4}
    assert client.post("/api/replay/speed", json={"speed": 3}).status_code == 422
    assert client.post("/api/replay/start", json={"count": 24}).json()["processed"] == 1
    deadline = time.monotonic() + 3
    while client.get("/api/replay").json()["phase"] != "completed" and time.monotonic() < deadline:
        time.sleep(0.02)
    assert client.get("/api/replay").json() == {"phase": "completed", "processed": 2, "total": 2}
    assert client.post("/api/replay/reset").json() == {"phase": "idle", "processed": 0, "total": 0}
    assert client.get("/api/stats").json()["total"] == 2


def test_clear_data_checks_scope_and_password(tmp_path, monkeypatch):
    monkeypatch.setenv("RESET_ADMIN_PASSWORD", "local-test-password")
    app = create_app(database_url=f"sqlite:///{tmp_path / 'secure.sqlite3'}")
    with TestClient(app) as protected:
        assert protected.get("/api/ui").json()["reset_mode"] == "password"
        submit(protected, DEMO.read_bytes())
        body = {"confirm": True, "password": "local-test-password"}
        assert protected.post("/api/data/clear", json={"confirm": True}).status_code == 403
        assert protected.post("/api/data/clear", json=body, headers={"Origin": "https://elsewhere.example"}).status_code == 403
        assert protected.get("/api/stats").json()["total"] == 5
        assert protected.post("/api/data/clear", json=body).json() == {"predictions": 5, "alerts": 4}
        assert protected.get("/api/alerts/page").json()["total"] == 0


def test_local_clear_and_large_stream_rejection(tmp_path, monkeypatch):
    from backend.limits import MAX_REQUEST_BYTES

    monkeypatch.setenv("RESET_ADMIN_PASSWORD", "")
    app = create_app(database_url=f"sqlite:///{tmp_path / 'local.sqlite3'}")
    with TestClient(app, base_url="http://localhost", client=("127.0.0.1", 12345)) as local:
        assert local.get("/api/ui").json()["reset_mode"] == "local"
        assert local.post("/api/data/clear", json={"confirm": True}).status_code == 200
        chunks = iter([b"x" * MAX_REQUEST_BYTES, b"x"])
        assert local.post("/api/predict/csv", content=chunks).status_code == 413
        assert local.post("/api/predict/csv", content=b"x" * (MAX_REQUEST_BYTES + 1)).status_code == 413


def test_optional_replay_download_checks_hash_and_reuses_file(tmp_path, monkeypatch):
    from hashlib import sha256
    from io import BytesIO
    from backend import replay_data

    target = tmp_path / "state" / "replay.txt"
    payload = b"download fixture"
    monkeypatch.setitem(replay_data.FILES, replay_data.TEST_NAME, sha256(payload).hexdigest())
    monkeypatch.setattr(replay_data, "urlopen", lambda *args, **kwargs: BytesIO(b"bad"))
    replay_data.prepare_replay_file(target, False)
    assert not target.exists()
    with pytest.raises(ValueError, match="checksum"):
        replay_data.prepare_replay_file(target, True)
    assert not target.exists()
    monkeypatch.setattr(replay_data, "urlopen", lambda *args, **kwargs: BytesIO(payload))
    replay_data.prepare_replay_file(target, True)
    assert target.read_bytes() == payload
    monkeypatch.setattr(replay_data, "urlopen", lambda *args, **kwargs: BytesIO(b"bad"))
    replay_data.prepare_replay_file(target, True)
    assert target.read_bytes() == payload
