import contextvars
import json
import logging
import logging.handlers
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .config import ROOT, settings

request_id_var: contextvars.ContextVar[str] = contextvars.ContextVar("request_id", default="-")

log = logging.getLogger("app.request")


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        data = {
            "ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
            "request_id": request_id_var.get(),
        }
        data.update(getattr(record, "extra_fields", {}))
        if record.exc_info:
            data["exc"] = self.formatException(record.exc_info)
        return json.dumps(data, default=str)


def setup_logging() -> None:
    handlers: list[logging.Handler] = [logging.StreamHandler()]
    if settings.log_file:
        path = ROOT / settings.log_file
        path.parent.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.handlers.RotatingFileHandler(path, maxBytes=10_000_000, backupCount=5))
    for h in handlers:
        h.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers = handlers
    root.setLevel(settings.log_level.upper())
    for name in ("uvicorn", "uvicorn.error"):
        lg = logging.getLogger(name)
        lg.handlers, lg.propagate = [], True
    logging.getLogger("uvicorn.access").disabled = True  # replaced by the request middleware
    logging.getLogger("httpx").setLevel(logging.WARNING)


def install(app: FastAPI) -> None:
    @app.middleware("http")
    async def request_logging(request: Request, call_next):
        rid = (request.headers.get("x-request-id") or "")[:64] or uuid.uuid4().hex[:12]
        request_id_var.set(rid)
        started = time.monotonic()
        try:
            response = await call_next(request)
        except Exception:
            # Bodies and auth headers are never logged: they hold health data and credentials.
            log.exception(
                "unhandled error",
                extra={"extra_fields": {
                    "method": request.method, "path": request.url.path,
                    "user_id": getattr(request.state, "user_id", None),
                    "query": str(request.url.query), "client": request.client.host if request.client else None,
                    "duration_ms": int((time.monotonic() - started) * 1000),
                }},
            )
            return JSONResponse({"detail": "Internal server error", "request_id": rid}, status_code=500,
                                headers={"x-request-id": rid})
        ms = int((time.monotonic() - started) * 1000)
        level = logging.ERROR if response.status_code >= 500 else logging.WARNING if response.status_code >= 400 else logging.INFO
        log.log(level, "request", extra={"extra_fields": {
            "method": request.method, "path": request.url.path, "status": response.status_code,
            "user_id": getattr(request.state, "user_id", None),
            "duration_ms": ms, "client": request.client.host if request.client else None,
        }})
        response.headers["x-request-id"] = rid
        return response
