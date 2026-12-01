import json
import logging
import logging.handlers
import os
from pathlib import Path

LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO").upper()
LOG_FILE = os.environ.get("FRONTEND_LOG_FILE", str(Path(__file__).resolve().parents[1] / "logs" / "frontend.log"))


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        data = {
            "ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        data.update(getattr(record, "extra_fields", {}))
        if record.exc_info:
            data["exc"] = self.formatException(record.exc_info)
        return json.dumps(data, default=str)


def _setup() -> None:
    root = logging.getLogger("frontend")
    if root.handlers:  # Streamlit reruns the script; configure once per process
        return
    handlers: list[logging.Handler] = [logging.StreamHandler()]
    if LOG_FILE:
        Path(LOG_FILE).parent.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.handlers.RotatingFileHandler(LOG_FILE, maxBytes=10_000_000, backupCount=5))
    for h in handlers:
        h.setFormatter(JsonFormatter())
        root.addHandler(h)
    root.setLevel(LOG_LEVEL)
    root.propagate = False


_setup()


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(f"frontend.{name}")
