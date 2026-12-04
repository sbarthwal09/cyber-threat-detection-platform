"""Launch one Uvicorn worker so the replay controller has a single owner."""

import logging

import uvicorn

from backend.config import load_settings

if __name__ == "__main__":
    settings = load_settings()
    level = "debug" if settings.debug else "info"
    logging.basicConfig(level=level.upper(), format="%(levelname)s %(name)s %(message)s")
    uvicorn.run("backend.main:app", host=settings.host, port=settings.port, log_level=level, workers=1)
