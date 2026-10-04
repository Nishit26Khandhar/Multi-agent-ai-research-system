"""
Retry logic — exponential backoff wrapper for external API calls.

Why this matters: every tool/agent so far either raises immediately
on failure (WebSearchTool, LLM calls) or fails soft silently
(WebScraperTool). Neither handles the single most common real-world
failure mode: a TRANSIENT error — a momentary network blip, a rate
limit, an API having a bad second. These usually succeed on retry
without any code changes needed, and NOT retrying means a single
flaky network moment kills an entire research run that otherwise
would have succeeded.

This uses `tenacity`, the standard Python retry library (used
internally by langchain itself), rather than hand-rolling retry loops
in every file — hand-rolled retry logic tends to drift inconsistently
file to file (different backoff strategies, different max attempts)
in ways that are hard to reason about later.
"""

from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception,
    before_sleep_log,
)
from utils.logging_config import get_logger

logger = get_logger(__name__)


# Error message substrings that indicate a PERMANENT failure — retrying
# cannot possibly help, so we should fail fast instead of wasting time
# on 3 retries with growing backoff. Discovered from real experience:
# an OpenAI "credit_balance_exhausted" 429 looks identical in type
# (RateLimitError) to a genuine transient rate limit, but no amount
# of retrying fixes an empty account balance — only adding credit does.
_NON_RETRYABLE_MESSAGE_MARKERS = (
    "insufficient_quota",
    "credit_balance_exhausted",
    "invalid_api_key",
    "invalid api key",
    "unauthorized",
    "incorrect_api_key",
)


def _is_transient_error(exception: BaseException) -> bool:
    """
    Predicate used by tenacity to decide whether an exception is
    worth retrying. Returns False (don't retry) for errors we know
    are permanent regardless of how many times we try again.
    """
    message = str(exception).lower()
    if any(marker in message for marker in _NON_RETRYABLE_MESSAGE_MARKERS):
        logger.error(f"Non-retryable error detected, failing fast: {exception}")
        return False
    return True


def with_retry(
    max_attempts: int = 3,
    min_wait_seconds: float = 1.0,
    max_wait_seconds: float = 10.0,
):
    """
    A configurable retry decorator for wrapping external API calls.

    Usage:
        @with_retry(max_attempts=3)
        def call_external_api(...):
            ...

    Exponential backoff (1s, 2s, 4s... capped at max_wait_seconds)
    rather than fixed-interval retry — this matters specifically for
    rate-limit errors: hammering an API that just told you to slow
    down, at a fixed short interval, makes the problem worse. Backing
    off exponentially gives whatever caused the failure (rate limit
    window, transient network issue) time to actually resolve.

    Uses _is_transient_error() (not a blanket "retry on any
    Exception") to decide whether an error is worth retrying at all.
    This distinction matters in practice: an OpenAI 429 for genuine
    rate limiting SHOULD be retried, but an OpenAI 429 for
    "insufficient_quota" (empty account balance) should fail
    immediately — no number of retries fixes a billing problem, and
    retrying just burns 1+2+4=7 seconds before failing anyway with
    the same error. See _NON_RETRYABLE_MESSAGE_MARKERS above.
    """
    return retry(
        stop=stop_after_attempt(max_attempts),
        wait=wait_exponential(multiplier=min_wait_seconds, max=max_wait_seconds),
        retry=retry_if_exception(_is_transient_error),
        before_sleep=before_sleep_log(logger, logger.level or 20),  # 20 = INFO
        reraise=True,  # after exhausting attempts (or hitting a
                        # non-retryable error), raise the real
                        # exception, not tenacity's internal
                        # RetryError — callers should see the
                        # original exception type/message.
    )


if __name__ == "__main__":
    # Quick manual smoke test — run with: python -m utils.retry
    # No API key needed — simulates a flaky function.
    from utils.logging_config import configure_logging, new_run_id

    configure_logging()
    new_run_id()

    attempt_count = {"n": 0}

    @with_retry(max_attempts=3, min_wait_seconds=0.1, max_wait_seconds=1.0)
    def flaky_function():
        attempt_count["n"] += 1
        if attempt_count["n"] < 3:
            raise ConnectionError(f"Simulated failure #{attempt_count['n']}")
        return "Success!"

    result = flaky_function()
    print(f"\nResult: {result} (took {attempt_count['n']} attempts)")
