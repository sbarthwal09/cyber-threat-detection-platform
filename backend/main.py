"""FastAPI entry point."""

from fastapi import FastAPI

app = FastAPI(title="Cyber Threat Detection Platform")


@app.get("/api/health")
def health() -> dict:
    """Confirm the web service is reachable."""
    return {"status": "ok"}
