"""
Logging configuration — replaces the scattered print() calls used
throughout Milestones 1-4 with proper structured logging.

Why this matters now (Phase 5) and not earlier: during Milestones 1-4,
print() was fine — we were building and manually eyeballing output in
a terminal. In production, you need logs that are: (1) queryable/
filterable by level and module, (2) attributable to a specific run
(so you can trace one user's request through 8 agent calls), and
(3) machine-parseable if they're going to a log aggregator (e.g.
CloudWatch, Datadog) rather than just a terminal.

This module centralizes logger configuration so every file does the
same `logger = get_logger(__name__)` pattern rather than each
inventing its own logging setup.
"""

import logging
import sys
import uuid
from contextvars import ContextVar

# Holds the current request/run ID so every log line emitted during
# one graph run can be tied back to that specific run — essential
# once multiple requests might be in flight concurrently (Phase 5:
# parallel execution, Phase 7: multi-user API). ContextVar (not a
# plain global) because it's async/thread-safe: each concurrent
# request gets its own isolated value.
_run_id_ctx: ContextVar[str] = ContextVar("run_id", default="no-run-id")


class RunIdFilter(logging.Filter):
    """Injects the current run_id into every log record automatically."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.run_id = _run_id_ctx.get()
        return True


def new_run_id() -> str:
    """
    Generate and set a new run ID for the current execution context.

    Call this once at the start of processing a query (e.g. in
    main.py before invoking the graph) so every log line during that
    run — across every agent and tool — carries the same ID.
    """
    run_id = str(uuid.uuid4())[:8]
    _run_id_ctx.set(run_id)
    return run_id


def configure_logging(level: int = logging.INFO) -> None:
    """
    Configure the root logger once at application startup.

    Format includes: timestamp, level, run_id, logger name (module),
    and message — enough to filter/grep logs by any of those
    dimensions without needing a log aggregator yet, while still
    being a format one COULD easily ingest into one later.
    """
    handler = logging.StreamHandler(sys.stdout)
    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | run=%(run_id)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    handler.setFormatter(formatter)
    handler.addFilter(RunIdFilter())

    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    # Avoid duplicate handlers if configure_logging() is accidentally
    # called more than once (e.g. once from main.py, once from a test).
    root_logger.handlers.clear()
    root_logger.addHandler(handler)

    # Quiet down noisy third-party libraries so our own logs aren't
    # drowned out by HTTP client debug chatter.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("openai").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """Standard entry point every module uses: `logger = get_logger(__name__)`."""
    return logging.getLogger(name)


if __name__ == "__main__":
    # Quick manual smoke test — run with: python -m utils.logging_config
    configure_logging()
    new_run_id()
    logger = get_logger(__name__)
    logger.info("This is an info message")
    logger.warning("This is a warning")
    logger.error("This is an error")
