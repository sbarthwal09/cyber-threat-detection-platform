"""Feed previously recorded test rows to the same prediction path as uploads."""

import asyncio
import logging
from collections.abc import Callable

import pandas as pd

LOGGER = logging.getLogger(__name__)
INTERVAL_SECONDS = 1.5


class Replay:
    """Track one cooperative replay task within the single demo server process."""

    def __init__(self, record: Callable, rows: pd.DataFrame | None):
        self.record = record
        self.rows = rows
        self.phase = "idle"
        self.processed = 0
        self.total = 0
        self.task = None
        self.stop_requested = asyncio.Event()

    def status(self) -> dict:
        """Return replay progress without including raw connection data."""
        return {"phase": self.phase, "processed": self.processed, "total": self.total}

    def start(self, count: int) -> dict:
        """Start from the first official test row and reject overlapping runs."""
        if self.phase == "running":
            raise RuntimeError("A replay is already running.")
        if self.rows is None:
            raise ValueError("Replay data or models are unavailable.")
        self.stop_requested.clear()
        self.total = min(count, len(self.rows))
        self.processed = 0
        self.phase = "running"
        self.task = asyncio.create_task(self.run())
        return self.status()

    async def run(self) -> None:
        """Perform blocking inference off the event loop and use a stop-aware timer."""
        try:
            for index in range(self.total):
                if self.stop_requested.is_set():
                    break
                await asyncio.to_thread(self.record, self.rows.iloc[[index]], "replay")
                self.processed += 1
                if self.processed < self.total:
                    try:
                        await asyncio.wait_for(self.stop_requested.wait(), INTERVAL_SECONDS)
                    except TimeoutError:
                        pass
            self.phase = "completed" if self.processed == self.total else "stopped"
        except Exception:
            LOGGER.exception("Replay failed")
            self.phase = "error"

    async def stop(self) -> dict:
        """Wait for an in-flight database write so no row arrives after a stop response."""
        if self.phase == "running":
            self.stop_requested.set()
            await self.task
        return self.status()
