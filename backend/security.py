"""Response hardening and a small in-memory limit for CSV uploads."""

import time
from collections import defaultdict, deque
from threading import Lock

from starlette.responses import JSONResponse

# The page loads only same-origin assets. Chart.js is vendored under frontend/vendor.
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Content-Security-Policy": (
        "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; "
        "connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'; "
        "object-src 'none'"
    ),
}


class SecurityHeaders:
    """Add conservative headers without overriding values set by a route."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_with_headers(message):
            if message["type"] == "http.response.start":
                present = {name.lower() for name, _ in message.get("headers", [])}
                for name, value in SECURITY_HEADERS.items():
                    if name.lower().encode() not in present:
                        message.setdefault("headers", []).append((name.encode(), value.encode()))
            await send(message)

        await self.app(scope, receive, send_with_headers)


class UploadRateLimiter:
    """Bound per-client upload requests so a hosted demo cannot be flooded."""

    def __init__(self, app, limit_per_minute: int = 30):
        self.app = app
        self.limit = limit_per_minute
        self.window = 60.0
        self.hits: dict[str, deque[float]] = defaultdict(deque)
        self.lock = Lock()

    async def __call__(self, scope, receive, send):
        if (
            self.limit > 0
            and scope["type"] == "http"
            and scope["method"] == "POST"
            and scope["path"] == "/api/predict/csv"
        ):
            client = scope.get("client") or ("unknown", 0)
            key = client[0]
            now = time.monotonic()
            with self.lock:
                queue = self.hits[key]
                while queue and now - queue[0] > self.window:
                    queue.popleft()
                if len(queue) >= self.limit:
                    response = JSONResponse(
                        {"detail": "Too many uploads. Wait a minute and try again."}, 429
                    )
                    await response(scope, receive, send)
                    return
                queue.append(now)
        await self.app(scope, receive, send)
