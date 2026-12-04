"""Reject oversized bodies before FastAPI starts decoding multipart uploads."""

from starlette.responses import JSONResponse

from backend.csv_input import MAX_UPLOAD_BYTES

# Leave room for multipart headers while retaining the exact CSV file limit.
MAX_REQUEST_BYTES = MAX_UPLOAD_BYTES + 64 * 1024


class RequestSizeLimit:
    def __init__(self, app, limit: int = MAX_REQUEST_BYTES):
        self.app = app
        self.limit = limit

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] not in {"POST", "PUT", "PATCH", "DELETE"}:
            await self.app(scope, receive, send)
            return

        too_large = JSONResponse({"detail": "Request is too large. CSV files may be up to 2 MiB."}, 413)
        headers = dict(scope["headers"])
        try:
            declared_size = int(headers.get(b"content-length", b"0"))
        except ValueError:
            await JSONResponse({"detail": "Invalid Content-Length."}, 400)(scope, receive, send)
            return
        if declared_size > self.limit:
            await too_large(scope, receive, send)
            return

        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            if len(body) + len(chunk) > self.limit:
                await too_large(scope, receive, send)
                return
            body.extend(chunk)
            if not message.get("more_body"):
                break

        pending = True

        async def replay_body():
            # Hand the bounded body back once. Preserve later disconnect messages.
            nonlocal pending
            if pending:
                pending = False
                return {"type": "http.request", "body": bytes(body), "more_body": False}
            return await receive()

        await self.app(scope, replay_body, send)
