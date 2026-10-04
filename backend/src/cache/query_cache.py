"""
Cache — TTL-based caching for expensive/repeated calls.

Role: avoid re-doing identical expensive work (a web search for the
exact same query, an LLM call with the exact same input) within a
short time window. This matters for both cost (fewer API calls) and
latency (a cache hit returns instantly).

Phase 7 update: backed by Redis instead of an in-memory dict, exactly
as anticipated in the original design note below — the public
interface (the @cached decorator) is unchanged, so
tools/search/web_search_tool.py and any other caller needs zero
changes. Only the internals of this file changed.

If Redis is unreachable (not running, wrong REDIS_URL, network
issue), this transparently falls back to the original in-memory TTL
behavior instead of crashing the app — a broken cache should degrade
performance, not take down search.

Why TTL (not permanent caching): search results and LLM outputs can
legitimately change over time (new web content, model updates) — an
unbounded cache risks serving stale results indefinitely. A TTL
forces periodic refresh.
"""

import os
import time
import hashlib
import functools
import pickle
import redis
from utils.logging_config import get_logger

logger = get_logger(__name__)


class RedisBackedCache:
    """
    Same public interface as the original in-memory TTLCache
    (get / set / clear / size) so nothing above this file needs to
    change. Backed by Redis when available; falls back to an
    in-memory dict automatically if Redis can't be reached.
    """

    def __init__(self, redis_url: str | None = None):
        self._redis_url = redis_url or os.environ.get("REDIS_URL", "redis://localhost:6379/0")
        self._client: "redis.Redis | None" = None
        self._fallback: dict[str, tuple[float, object]] = {}
        self._connect()

    def _connect(self) -> None:
        try:
            self._client = redis.from_url(self._redis_url, socket_connect_timeout=2)
            self._client.ping()
            logger.info(f"Connected to Redis at {self._redis_url}")
        except Exception as exc:
            logger.warning(f"Redis unavailable ({exc}) — using in-memory fallback cache")
            self._client = None

    def get(self, key: str):
        if self._client is not None:
            try:
                raw = self._client.get(key)
                return pickle.loads(raw) if raw is not None else None
            except Exception as exc:
                logger.warning(f"Redis GET failed ({exc}) — switching to in-memory fallback")
                self._client = None
        entry = self._fallback.get(key)
        if entry is None:
            return None
        expires_at, value = entry
        if time.time() > expires_at:
            del self._fallback[key]
            return None
        return value

    def set(self, key: str, value, ttl_seconds: int) -> None:
        if self._client is not None:
            try:
                self._client.set(key, pickle.dumps(value), ex=ttl_seconds)
                return
            except Exception as exc:
                logger.warning(f"Redis SET failed ({exc}) — switching to in-memory fallback")
                self._client = None
        self._fallback[key] = (time.time() + ttl_seconds, value)

    def clear(self) -> None:
        if self._client is not None:
            try:
                self._client.flushdb()
                return
            except Exception as exc:
                logger.warning(f"Redis CLEAR failed ({exc})")
        self._fallback.clear()

    def size(self) -> int:
        if self._client is not None:
            try:
                return self._client.dbsize()
            except Exception as exc:
                logger.warning(f"Redis SIZE failed ({exc})")
        return len(self._fallback)


# Module-level singleton — one shared cache for the whole process,
# same reasoning as agents being instantiated once in nodes.py rather
# than per-call.
_global_cache = RedisBackedCache()


def _make_cache_key(func_name: str, args: tuple, kwargs: dict) -> str:
    """
    Build a deterministic cache key from the function name + its
    arguments. Hashed (not raw-concatenated) so long arguments (like
    a full query string) still produce a fixed-length, safe dict key.
    """
    raw = f"{func_name}:{args}:{sorted(kwargs.items())}"
    return hashlib.sha256(raw.encode()).hexdigest()


def cached(ttl_seconds: int = 3600):
    """
    Decorator that caches a function's return value for ttl_seconds,
    keyed on its arguments.

    Usage:
        @cached(ttl_seconds=1800)
        def expensive_call(query: str):
            ...

    Deliberately skips caching the `self` argument's identity when
    used on instance methods — two calls to the same query on two
    different tool instances should still hit the same cache entry,
    since the tools themselves are stateless wrappers around external
    APIs. Achieved by excluding args[0] (self) from the cache key
    below when present.
    """

    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            key_args = args[1:] if args and hasattr(args[0], func.__name__) else args
            cache_key = _make_cache_key(func.__qualname__, key_args, kwargs)

            cached_value = _global_cache.get(cache_key)
            if cached_value is not None:
                logger.info(f"Cache HIT for {func.__qualname__}{key_args}")
                return cached_value

            logger.info(f"Cache MISS for {func.__qualname__}{key_args}")
            result = func(*args, **kwargs)
            _global_cache.set(cache_key, result, ttl_seconds)
            return result

        return wrapper

    return decorator


if __name__ == "__main__":
    # Quick manual smoke test — run with: python -m cache.query_cache
    # Works whether or not Redis is running (falls back automatically).
    from utils.logging_config import configure_logging, new_run_id

    configure_logging()
    new_run_id()

    call_count = {"n": 0}

    @cached(ttl_seconds=2)
    def slow_function(x: int) -> int:
        call_count["n"] += 1
        return x * 2

    print(slow_function(5))  # miss -> computes
    print(slow_function(5))  # hit -> cached
    print(f"Function actually executed {call_count['n']} time(s) for 2 identical calls")
    assert call_count["n"] == 1, "Expected cache hit to prevent second execution"

    print("Waiting 2.1s for TTL to expire...")
    time.sleep(2.1)
    print(slow_function(5))  # miss again -> TTL expired
    print(f"Function executed {call_count['n']} time(s) total after TTL expiry")
    assert call_count["n"] == 2, "Expected TTL expiry to trigger recomputation"
    print("All cache assertions passed.")
