"""
Web Search Tool — wraps the Tavily Search API.

Why Tavily over raw Google/Bing/DuckDuckGo wrappers:
Tavily is purpose-built for LLM agents. It returns clean, pre-summarized
results (title, url, content snippet, relevance score) instead of raw
HTML or ad-cluttered SERPs, which means less post-processing work for
the Search Agent and fewer tokens wasted on noise.

This tool is intentionally "dumb" — it does one job (query -> results)
and returns structured data. All orchestration logic (how many queries
to run, how to combine results) lives in the Search Agent, not here.
Keeping tools single-purpose is what makes them reusable across agents
later (e.g. Verification Agent will also want to call this tool).
"""

import os
from typing import List, TypedDict
from dotenv import load_dotenv
from tavily import TavilyClient
from utils.retry import with_retry
from utils.logging_config import get_logger
from cache.query_cache import cached

load_dotenv()
logger = get_logger(__name__)


class WebSearchResult(TypedDict):
    title: str
    url: str
    content: str      # short content snippet returned by Tavily
    score: float       # Tavily's own relevance score (0-1)


class WebSearchTool:
    """Thin wrapper around the Tavily API for agent use."""

    def __init__(self, api_key: str | None = None, max_results: int = 5):
        # Falls back to TAVILY_API_KEY env var if not passed explicitly.
        key = api_key or os.environ.get("TAVILY_API_KEY")
        if not key:
            raise ValueError(
                "Tavily API key not found. Set TAVILY_API_KEY in your .env "
                "or pass api_key explicitly."
            )
        self.client = TavilyClient(api_key=key)
        self.max_results = max_results

    @cached(ttl_seconds=1800)  # 30 min — search results don't need to be
    # ultra-fresh; this mainly saves repeated calls within a single
    # multi-subtask research run or during iterative testing.
    @with_retry(max_attempts=3, min_wait_seconds=1.0, max_wait_seconds=8.0)
    def search(self, query: str) -> List[WebSearchResult]:
        """
        Run a single search query and return structured results.

        Phase 5 update: now wrapped with retry + exponential backoff
        (see utils/retry.py) — transient network issues or momentary
        Tavily rate limits are retried automatically up to 3 times
        before this raises. Genuine failures (bad API key, etc.)
        still raise after exhausting retries — this doesn't mask real
        problems, it only smooths over transient ones.
        """
        logger.info(f"Searching web for: '{query}'")
        try:
            response = self.client.search(
                query=query,
                max_results=self.max_results,
                search_depth="basic",  # "advanced" costs more credits; fine for Milestone 1
            )
        except Exception as e:
            logger.warning(f"Tavily search attempt failed for '{query}': {e}")
            # Re-raised (not swallowed) so @with_retry can catch it and
            # decide whether to retry or give up.
            raise RuntimeError(f"Tavily search failed for query '{query}': {e}") from e

        results: List[WebSearchResult] = []
        for item in response.get("results", []):
            results.append(
                WebSearchResult(
                    title=item.get("title", ""),
                    url=item.get("url", ""),
                    content=item.get("content", ""),
                    score=item.get("score", 0.0),
                )
            )
        logger.info(f"Found {len(results)} results for '{query}'")
        return results


if __name__ == "__main__":
    # Quick manual smoke test — run with: python -m tools.search.web_search_tool
    tool = WebSearchTool()
    for r in tool.search("LangGraph multi-agent architecture best practices"):
        print(f"- {r['title']} ({r['score']:.2f}) -> {r['url']}")
