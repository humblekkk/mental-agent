"""Structured logging configuration using structlog.

Provides:
- JSON-formatted structured logs (human-readable console in dev mode).
- Automatic request_id injection via context variable.
- A helper `log` object for use across services.
"""

import logging
import sys
from contextvars import ContextVar
from typing import Any

import structlog

from app.core.config import settings

# ── Context variable for request-scoped data ────────────────────

request_id_ctx: ContextVar[str] = ContextVar("request_id", default="")
"""Per-request UUID set by RequestIDMiddleware, available to all loggers."""


# ── Timestamp formatter ──────────────────────────────────────────

class _LocalTimestamp:
    """Structlog processor: add ISO 8601 timestamp in local time."""

    def __call__(self, _logger, _method_name: str, event_dict: dict) -> dict:
        from datetime import datetime

        event_dict.setdefault(
            "timestamp", datetime.now().strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3]
        )
        return event_dict


# ── Request-id injection ─────────────────────────────────────────

def _inject_request_id(_logger, _method_name: str, event_dict: dict) -> dict:
    """Merge the current request_id into every log event."""
    rid = request_id_ctx.get("")
    if rid:
        event_dict.setdefault("request_id", rid)
    return event_dict


# ── Setup ────────────────────────────────────────────────────────


def setup_logging() -> None:
    """Configure structlog as the global logging backend.

    - Development (APP_ENV=development): colored console output.
    - Production (anything else): JSON lines to stdout.
    """

    is_dev = settings.app_env == "development"

    # Shared processors
    shared_processors: list[Any] = [
        structlog.contextvars.merge_contextvars,
        _inject_request_id,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        _LocalTimestamp(),
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
    ]

    if is_dev:
        # Human-readable console output
        renderer = structlog.dev.ConsoleRenderer(colors=True)
    else:
        # Machine-readable JSON
        renderer = structlog.processors.JSONRenderer(ensure_ascii=False)

    shared_processors.append(structlog.stdlib.ProcessorFormatter.wrap_for_formatter)

    # Configure structlog
    structlog.configure(
        processors=shared_processors,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    # Bridge to stdlib logging
    formatter = structlog.stdlib.ProcessorFormatter(
        foreign_pre_chain=[
            structlog.contextvars.merge_contextvars,
            _inject_request_id,
            structlog.stdlib.add_log_level,
            _LocalTimestamp(),
        ],
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            renderer,
        ],
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.addHandler(handler)
    root_logger.setLevel(logging.INFO if not is_dev else logging.DEBUG)

    # Quiet noisy third-party loggers
    for noisy in ("uvicorn.access", "qdrant_client", "httpx", "httpcore", "urllib3"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    logging.getLogger("app").setLevel(logging.DEBUG if is_dev else logging.INFO)


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    """Return a structlog logger bound to the given name.

    Usage:
        from app.core.logging_config import get_logger
        logger = get_logger(__name__)
        logger.info("something happened", user_id=42, duration_ms=12.3)
    """
    return structlog.get_logger(name or __name__)
