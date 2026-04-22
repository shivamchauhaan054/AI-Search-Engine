"""
Structured Logging Utilities.

Provides consistent, structured logging with request tracing
and configurable output formats.
"""

import logging
import sys
from typing import Any

import structlog
from structlog.types import Processor

from ai_orchestrator_core.config.settings import get_settings


def setup_logging() -> None:
    """
    Configure structured logging for the application.

    Sets up both structlog and standard library logging
    with consistent formatting and log levels.
    """
    settings = get_settings()

    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, settings.log_level),
    )

    # Shared processors for structlog
    shared_processors: list[Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.CallsiteParameterAdder(
            {
                structlog.processors.CallsiteParameter.FILENAME,
                structlog.processors.CallsiteParameter.LINENO,
            }
        ),
    ]

    structlog.configure(
        processors=shared_processors
        + [
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    formatter = structlog.stdlib.ProcessorFormatter(
        # These run solely on stdlib logging output
        foreign_pre_chain=shared_processors,
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            structlog.dev.ConsoleRenderer(colors=True)
            if settings.is_development
            else structlog.processors.JSONRenderer(),
        ],
    )

    handler = logging.StreamHandler()
    handler.setFormatter(formatter)
    root_logger = logging.getLogger()
    root_logger.handlers = [handler]
    root_logger.setLevel(getattr(logging, settings.log_level))


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """
    Get a structured logger for a module.

    Args:
        name: Module name (typically __name__)

    Returns:
        Configured structlog logger
    """
    return structlog.get_logger(name)


class RequestContextLogger:
    """
    Context manager for adding request context to all log messages.

    Usage:
        async with RequestContextLogger(request_id="123", session_id="456"):
            logger.info("Processing request")  # Includes request_id and session_id
    """

    def __init__(self, **context: Any) -> None:
        """Initialize with context variables."""
        self.context = context
        self._token = None

    async def __aenter__(self) -> "RequestContextLogger":
        """Enter context and bind variables."""
        self._token = structlog.contextvars.bind_contextvars(**self.context)
        return self

    async def __aexit__(self, *args: Any) -> None:
        """Exit context and unbind variables."""
        structlog.contextvars.unbind_contextvars(*self.context.keys())

    def __enter__(self) -> "RequestContextLogger":
        """Sync enter for non-async usage."""
        self._token = structlog.contextvars.bind_contextvars(**self.context)
        return self

    def __exit__(self, *args: Any) -> None:
        """Sync exit."""
        structlog.contextvars.unbind_contextvars(*self.context.keys())


def bind_request_context(
    request_id: str | None = None,
    session_id: str | None = None,
    **extra: Any,
) -> None:
    """
    Bind request context variables for logging.

    Args:
        request_id: Request identifier
        session_id: Session identifier
        **extra: Additional context variables
    """
    context = {}
    if request_id:
        context["request_id"] = request_id
    if session_id:
        context["session_id"] = session_id
    context.update(extra)

    structlog.contextvars.bind_contextvars(**context)


def clear_request_context() -> None:
    """Clear all request context variables."""
    structlog.contextvars.clear_contextvars()


# Initialize logging on module import
setup_logging()
