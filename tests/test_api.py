"""Exercise the real saved pipelines through FastAPI with a temporary SQLite file."""

import csv
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

import joblib
import pytest
from fastapi.testclient import TestClient

from backend.config import load_settings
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
    app = create_app(
        database_url=f"sqlite:///{tmp_path / 'test.sqlite3'}", test_data_path=replay,
        replay_interval=0.02,
    )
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
    client.app.state.replay.interval = 5.0
    assert client.post("/api/replay/start", json={"count": 2}).json()["phase"] == "running"
    assert client.post("/api/replay/start", json={"count": 2}).status_code == 409
    deadline = time.monotonic() + 3
    while client.get("/api/replay").json()["processed"] == 0 and time.monotonic() < deadline:
        time.sleep(0.02)
    result = client.post("/api/replay/stop").json()
    assert result["phase"] == "stopped"
    assert 1 <= result["processed"] <= 2
    assert client.get("/api/stats").json()["total"] == result["processed"]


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
    client.app.state.replay.interval = 5.0
    assert client.post("/api/replay/start", json={"count": 2, "speed": 1}).status_code == 200
    deadline = time.monotonic() + 3
    while client.get("/api/replay").json()["processed"] == 0 and time.monotonic() < deadline:
        time.sleep(0.02)
    paused = client.post("/api/replay/pause").json()
    assert paused["phase"] == "paused"
    assert 1 <= paused["processed"] <= 2
    assert client.post("/api/replay/speed", json={"speed": 4}).json() == {"speed": 4}
    assert client.post("/api/replay/speed", json={"speed": 3}).status_code == 422
    assert client.post("/api/replay/start", json={"count": 24}).json()["processed"] == paused["processed"]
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


def test_security_headers_and_ui_controls(client):
    for path in ("/", "/api/health"):
        response = client.get(path)
        assert response.headers["x-content-type-options"] == "nosniff"
        assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
    config = client.get("/api/ui").json()
    assert {12, 24, 50, 100}.issubset(config["replay_counts"])
    assert config["replay_interval"] == 0.02
    assert config["alert_page_max"] == 10_000
    assert config["upload_rate_limit"] == 30


def test_upload_rate_limit_returns_429(tmp_path):
    app = create_app(
        database_url=f"sqlite:///{tmp_path / 'limited.sqlite3'}", upload_rate_limit=1,
        replay_interval=0.02,
    )
    with TestClient(app) as limited:
        assert submit(limited, DEMO.read_bytes()).status_code == 200
        response = submit(limited, DEMO.read_bytes())
        assert response.status_code == 429
        assert "Too many uploads" in response.json()["detail"]
        assert response.headers["x-content-type-options"] == "nosniff"


def test_malformed_bundle_fails_closed(tmp_path):
    for name, contents in (("wrong-shape.joblib", {"models": {}}), ("corrupt.joblib", None)):
        path = tmp_path / name
        if contents is None:
            path.write_bytes(b"not a joblib bundle")
        else:
            joblib.dump(contents, path)
        app = create_app(database_url=f"sqlite:///{tmp_path / (name + '.sqlite3')}", model_path=path)
        with TestClient(app) as broken:
            assert broken.get("/api/health").json()["status"] == "setup_required"
            assert submit(broken, DEMO.read_bytes()).status_code == 503
            assert broken.post("/api/replay/start", json={"count": 2}).status_code == 503


def test_export_includes_saved_context_fields(client):
    submit(client, DEMO.read_bytes())
    export = client.get("/api/alerts/export.csv")
    rows = list(csv.DictReader(export.text.splitlines()))
    assert set(rows[0]) == {
        "id", "prediction_id", "created_at", "severity", "category", "source", "confidence",
        "attack_score", "category_score", "protocol_type", "service", "flag",
    }
    assert rows[0]["protocol_type"]
    assert rows[0]["service"]
    assert 0 <= float(rows[0]["attack_score"]) <= 1
    assert 0 <= float(rows[0]["category_score"]) <= 1


def test_csv_validation_edge_cases(client):
    duplicate = submit(client, b"duration,duration\n1,2\n")
    assert duplicate.status_code == 422
    assert "unique" in duplicate.json()["detail"]
    missing = submit(client, b"duration\n1\n")
    assert missing.status_code == 422
    assert "Missing columns" in missing.json()["detail"]
    empty = submit(client, b"")
    assert empty.status_code == 422
    bom = submit(client, b"\xef\xbb\xbf" + DEMO.read_bytes())
    assert bom.status_code == 200
    assert client.get("/api/stats").json()["total"] == 5


def test_csv_row_limit_and_metadata_columns(client):
    with DEMO.open(newline="", encoding="utf-8") as handle:
        header, first, *_ = list(csv.reader(handle))
    labelled = header + ["label", "difficulty"]
    payload = ",".join(labelled) + "\n" + ",".join(first + ["normal", "0"]) + "\n"
    assert submit(client, payload.encode()).status_code == 200
    oversized = ",".join(header) + "\n" + (",".join(first) + "\n") * 5001
    response = submit(client, oversized.encode())
    assert response.status_code == 422
    assert "5,000" in response.json()["detail"]


def test_alert_page_size_and_page_cap(client):
    submit(client, DEMO.read_bytes())
    page = client.get("/api/alerts/page", params={"size": 2}).json()
    assert page["size"] == 2 and len(page["items"]) == 2
    assert client.get("/api/alerts/page", params={"page": 10_001}).status_code == 422
    assert client.get("/api/alerts/page", params={"size": 101}).status_code == 422


def test_schema_version_and_indexes(client):
    with client.app.state.sessions() as db:
        indexes = {
            row[0] for row in db.connection().exec_driver_sql(
                "SELECT name FROM sqlite_master WHERE type = 'index'"
            )
        }
        version = db.connection().exec_driver_sql(
            "SELECT value FROM schema_meta WHERE key = 'version'"
        ).scalar()
    assert {"ix_alerts_severity", "ix_predictions_category", "ix_predictions_confidence"} <= indexes
    assert version == "1"


def test_settings_validation(monkeypatch):
    monkeypatch.setenv("PORT", "not-a-number")
    with pytest.raises(ValueError, match="PORT"):
        load_settings()
    monkeypatch.delenv("PORT")
    monkeypatch.setenv("REPLAY_COUNT", "0")
    with pytest.raises(ValueError, match="REPLAY_COUNT"):
        load_settings()
    monkeypatch.delenv("REPLAY_COUNT")
    monkeypatch.setenv("REPLAY_INTERVAL_SECONDS", "0")
    with pytest.raises(ValueError, match="REPLAY_INTERVAL_SECONDS"):
        load_settings()
    monkeypatch.delenv("REPLAY_INTERVAL_SECONDS")
    monkeypatch.setenv("REPLAY_INTERVAL_SECONDS", "nan")
    with pytest.raises(ValueError, match="REPLAY_INTERVAL_SECONDS"):
        load_settings()
    monkeypatch.delenv("REPLAY_INTERVAL_SECONDS")
    monkeypatch.setenv("UPLOAD_RATE_LIMIT", "-1")
    with pytest.raises(ValueError, match="UPLOAD_RATE_LIMIT"):
        load_settings()


def test_replay_count_bounds(client):
    assert client.post("/api/replay/start", json={"count": 0}).status_code == 422
    assert client.post("/api/replay/start", json={"count": 201}).status_code == 422
