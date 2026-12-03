"""Exercise the FastAPI entry point."""

from fastapi.testclient import TestClient

from backend.main import app


def test_health():
    with TestClient(app) as client:
        assert client.get("/api/health").json()["status"] == "ok"
