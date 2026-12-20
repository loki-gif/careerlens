import asyncio
import json
import logging
from secrets import token_hex
from threading import BoundedSemaphore
from time import perf_counter

from fastapi.responses import JSONResponse
from starlette.datastructures import Headers, MutableHeaders

from .settings import HOSTS

logger = logging.getLogger("career_api")


class Failure(Exception):
    def __init__(self, status, code, message, retryable=False):
        self.status = status
        self.code = code
        self.message = message
        self.retryable = retryable
        self.diagnostics = []


def problem(scope, exc):
    scope["error_code"] = exc.code
    return JSONResponse({"error": {"code": exc.code, "message": exc.message,
                                   "request_id": scope["request_id"], "retryable": exc.retryable, **({"diagnostics": exc.diagnostics} if exc.diagnostics else {})}},
                        status_code=exc.status)


class Boundary:
    """Bound admission and body bytes before multipart parsing, even without Content-Length."""
    def __init__(self, app, settings):
        self.app = app
        self.settings = settings
        self.slots = BoundedSemaphore(settings.concurrency)

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        start = perf_counter()
        scope["request_id"] = token_hex(16)
        status = None
        acquired = False

        async def respond(message):
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                headers = MutableHeaders(scope=message)
                headers["X-Request-ID"] = scope["request_id"]
                headers["Cache-Control"] = "no-store"
                headers["X-Content-Type-Options"] = "nosniff"
                headers["X-Frame-Options"] = "DENY"
                headers["Referrer-Policy"] = "no-referrer"
                headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
            await send(message)

        try:
            headers = Headers(scope=scope)
            host = headers.get("host", "")
            if host.count(":") == 1 or "]:" in host:
                host = host.rsplit(":", 1)[0]
            if host not in HOSTS or (headers.get("origin") and headers["origin"] not in
                    (*self.settings.origins, "http://" + headers["host"])):
                raise Failure(403, "LOCAL_ONLY", "Use an approved loopback host and origin.")
            if scope["method"] in ("POST", "PATCH"):
                acquired = self.slots.acquire(blocking=False)
                if not acquired:
                    raise Failure(503, "BUSY", "All analysis slots are in use.", True)
                limit = (2*self.settings.file_bytes + 4*self.settings.job_chars + 65536
                         if scope["path"].rstrip("/") == "/api/v1/analyses" else 16384)
                length = headers.get("content-length", "0")
                if not length.isdecimal() or len(length) > 12 or int(length) > limit:
                    raise Failure(413, "REQUEST_TOO_LARGE", "Reduce the upload size.")
                body = bytearray()
                deadline = asyncio.get_running_loop().time() + self.settings.body_seconds
                while True:
                    try:
                        async with asyncio.timeout_at(deadline):
                            event = await receive()
                    except TimeoutError:
                        raise Failure(408, "REQUEST_TIMEOUT", "Upload timed out. Submit again.", True) from None
                    if event["type"] == "http.disconnect":
                        return
                    if len(body) + len(event["body"]) > limit:
                        raise Failure(413, "REQUEST_TOO_LARGE", "Reduce the upload size.")
                    body.extend(event["body"])
                    if not event.get("more_body"):
                        break

                media = headers.get("content-type", "").split(";")[0].strip().lower()
                if body and scope["path"].rstrip("/") != "/api/v1/analyses" and media != "application/json":
                    raise Failure(415, "JSON_REQUIRED", "Use application/json for this request.")

                async def replay():
                    nonlocal body
                    if body is None:
                        return await receive()
                    payload, body = bytes(body), None
                    return {"type": "http.request", "body": payload, "more_body": False}

                await self.app(scope, replay, respond)
            else:
                await self.app(scope, receive, respond)
        except Exception as exc:
            if status is None:
                failure = exc if isinstance(exc, Failure) else Failure(500, "INTERNAL_ERROR", "Processing failed.")
                await problem(scope, failure)(scope, receive, respond)
        finally:
            if acquired:
                self.slots.release()
            logger.info(json.dumps(dict(request_id=scope["request_id"], status=status,
                         endpoint=getattr(scope.get("route"), "path", "unmatched"),
                         error=scope.get("error_code"), ms=round((perf_counter()-start)*1000, 2),
                         **scope.get("metrics", {}))))
