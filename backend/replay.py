"""Replay stored test rows with cooperative pause, stop, and speed controls."""

import asyncio
import logging
from collections.abc import Callable

import pandas as pd

LOGGER = logging.getLogger(__name__)
INTERVAL_SECONDS = 1.5
SPEEDS = (1, 2, 4)
REPLAY_COUNTS = (12, 24, 50, 100)


class Replay:
    """Track the cursor in one server process and finish writes before changing state."""

    def __init__(self, record: Callable, rows: pd.DataFrame | None, interval: float = INTERVAL_SECONDS):
        self.record = record
        self.rows = rows
        self.interval = float(interval)
        self.phase = "idle"
        self.processed = 0
        self.total = 0
        self.speed = 1
        self.task = None
        self.changed = asyncio.Event()
        self.command_lock = asyncio.Lock()

    def status(self) -> dict:
        """Keep the existing replay response shape for all control routes."""
        return {"phase": self.phase, "processed": self.processed, "total": self.total}

    async def start(self, count: int, speed: int | None = None) -> dict:
        """Resume at the paused cursor, or start a fresh run from the first row."""
        async with self.command_lock:
            if self.phase == "running":
                raise RuntimeError("A replay is already running.")
            if self.rows is None:
                raise ValueError("Replay data or models are unavailable.")
            if self.phase != "paused":
                self.total = min(count, len(self.rows))
                self.processed = 0
            if speed is not None:
                self.speed = speed
            self.phase = "running"
            self.task = asyncio.create_task(self.run())
            return self.status()

    async def run(self) -> None:
        """Infer off the event loop and wake the timer when a control changes."""
        try:
            while self.phase == "running" and self.processed < self.total:
                index = self.processed
                await asyncio.to_thread(self.record, self.rows.iloc[[index]], "replay")
                self.processed += 1
                if self.processed == self.total:
                    self.phase = "completed"
                    break
                while self.phase == "running":
                    self.changed.clear()
                    try:
                        await asyncio.wait_for(self.changed.wait(), self.interval / self.speed)
                    except TimeoutError:
                        break
        except Exception:
            LOGGER.exception("Replay failed")
            self.phase = "error"

    async def _halt(self, phase: str) -> dict:
        """Drain a row in flight before another control can take the cursor."""
        if self.phase in {"running", "paused"}:
            self.phase = phase
            self.changed.set()
            await self.task
        return self.status()

    async def pause(self) -> dict:
        async with self.command_lock:
            if self.phase == "running":
                return await self._halt("paused")
            return self.status()

    async def stop(self) -> dict:
        async with self.command_lock:
            return await self._halt("stopped")

    async def reset(self, clear=None) -> dict:
        """Reset progress and optionally clear the database before allowing a fresh run."""
        async with self.command_lock:
            await self._halt("stopped")
            if clear is not None:
                await asyncio.to_thread(clear)
            self.phase = "idle"
            self.processed = self.total = 0
            return self.status()

    async def set_speed(self, speed: int) -> dict:
        async with self.command_lock:
            self.speed = speed
            self.changed.set()
            return {"speed": self.speed}
