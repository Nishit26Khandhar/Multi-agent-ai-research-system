"""
Search Agent

Role: For each subtask from the Planner, search the web and scrape
the most relevant results into clean text — producing evidence that
downstream agents (RAG/Report) can reason over.

This agent is the orchestration layer between two single-purpose
tools (WebSearchTool, WebScraperTool). It owns the *policy* decisions
that shouldn't live inside either tool:
  - how many search results to actually scrape (vs. just cite the snippet)
  - what to do when scraping fails
  - how to shape results into the SearchResult format state.py expects

Keeping this policy here — not in the tools — is what lets us reuse
both tools unchanged when we build the Verification Agent later,
which will want different policy (e.g. scrape everything, trust
nothing from a single source).
"""

import sys
import os
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from tools.search.web_search_tool import WebSearchTool
from tools.scraping.web_scraper_tool import WebScraperTool
from graph.state import SearchResult
from utils.logging_config import get_logger

logger = get_logger(__name__)


class SearchAgent:
    """
    Runs search + scrape for one or more subtasks and returns
    structured SearchResult objects matching the shared graph state.
    """

    def __init__(
        self,
        search_tool: WebSearchTool | None = None,
        scraper_tool: WebScraperTool | None = None,
        max_results_per_subtask: int = 3,
        scrape_top_n: int = 2,
    ):
        # Tools are injectable (default to real instances if not passed)
        # so we can swap in mocks/fakes for unit testing without hitting
        # live APIs — important once we get to Phase 6 evaluation.
        self.search_tool = search_tool or WebSearchTool(max_results=max_results_per_subtask)
        self.scraper_tool = scraper_tool or WebScraperTool()

        # Policy: only scrape the top N results per subtask, not all of
        # them. Scraping is slower and more failure-prone than search,
        # and the search snippet is often "good enough" for lower-ranked
        # results. This keeps latency reasonable in Milestone 1.
        self.scrape_top_n = scrape_top_n

    def research_subtask(self, subtask: str) -> list[SearchResult]:
        """Search + scrape for a single subtask, return SearchResults."""
        results: list[SearchResult] = []

        search_hits = self.search_tool.search(subtask)

        for i, hit in enumerate(search_hits):
            should_scrape = i < self.scrape_top_n

            content = hit["content"]  # fallback: the search snippet itself
            if should_scrape:
                scraped = self.scraper_tool.scrape(hit["url"])
                if scraped["success"] and scraped["text"]:
                    content = scraped["text"]
                # If scraping fails, we silently fall back to the
                # snippet rather than dropping the source entirely —
                # a short snippet is still better than no evidence.

            results.append(
                SearchResult(
                    subtask=subtask,
                    source_url=hit["url"],
                    title=hit["title"],
                    content=content,
                    raw_snippet=hit["content"],
                )
            )

        return results

    def research(self, subtasks: list[str], parallel: bool = True) -> list[SearchResult]:
        """
        Run research across all subtasks — in parallel by default
        (Phase 5.3).

        Why this is safe to parallelize NOW when it wasn't attempted
        in Milestone 1: state.py's `search_results` field was defined
        from day one with an `operator.add` reducer specifically so
        that multiple nodes/branches contributing results would merge
        correctly instead of overwriting each other. That design
        decision is what makes this change low-risk — we're not
        working around a fragile assumption, we're exercising a
        capability the state schema was built to support.

        Why ThreadPoolExecutor (not asyncio): each research_subtask()
        call is I/O-bound (waiting on Tavily + trafilatura network
        calls), not CPU-bound — threads are the right tool for
        I/O-bound concurrency in Python without needing to rewrite
        every tool as async. Rewriting the whole tool chain as
        async/await would be a larger, riskier change for a
        proportionally small additional speedup here.

        `parallel` stays a parameter (not hardcoded True) so tests or
        debugging sessions can force sequential execution — parallel
        output ordering is non-deterministic (whichever subtask
        finishes first returns first), which sometimes makes
        debugging a specific failure harder to reason about.
        """
        if not subtasks:
            return []

        if not parallel or len(subtasks) == 1:
            return self._research_sequential(subtasks)

        return self._research_parallel(subtasks)

    def _research_sequential(self, subtasks: list[str]) -> list[SearchResult]:
        all_results: list[SearchResult] = []
        for subtask in subtasks:
            try:
                all_results.extend(self.research_subtask(subtask))
            except Exception as e:
                logger.warning(f"Subtask failed: '{subtask}' -> {e}")
        return all_results

    def _research_parallel(self, subtasks: list[str]) -> list[SearchResult]:
        all_results: list[SearchResult] = []

        # max_workers capped at len(subtasks) — no point spinning up
        # more threads than there is work to distribute across them.
        with ThreadPoolExecutor(max_workers=min(len(subtasks), 5)) as executor:
            future_to_subtask = {
                executor.submit(self.research_subtask, subtask): subtask
                for subtask in subtasks
            }

            for future in as_completed(future_to_subtask):
                subtask = future_to_subtask[future]
                try:
                    all_results.extend(future.result())
                except Exception as e:
                    # Same fail-soft philosophy as sequential mode —
                    # one subtask's failure doesn't abort the others,
                    # which are running independently in their own
                    # threads and unaffected by this one's exception.
                    logger.warning(f"Subtask failed: '{subtask}' -> {e}")

        return all_results


if __name__ == "__main__":
    # Quick manual smoke test — run with: python -m agents.search_agent
    agent = SearchAgent()
    results = agent.research(
        ["LangGraph architecture for multi-agent systems"]
    )
    for r in results:
        print(f"- {r['title']} ({r['source_url']})")
        print(f"  {r['content'][:150]}...")
