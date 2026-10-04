"""
Web Scraper Tool — wraps trafilatura for clean content extraction.

Why trafilatura over raw BeautifulSoup:
Tavily's search results give us short snippets, not full page content.
When the Search Agent needs the *full* article (not just a snippet) to
hand to the Research/Report agent, we need to fetch and extract clean
main-content text — stripping nav bars, ads, cookie banners, etc.
trafilatura is purpose-built for this and handles a much wider range of
real-world page structures reliably than a hand-rolled BeautifulSoup
parser would, without us having to maintain site-specific selectors.

Like the search tool, this is a single-purpose tool: URL in, clean text
out. No retry/caching/rate-limiting yet — that's Phase 5.
"""

import trafilatura
from typing import Optional, TypedDict


class ScrapedPage(TypedDict):
    url: str
    title: Optional[str]
    text: str
    success: bool


class WebScraperTool:
    """Fetches a URL and extracts clean, readable main-content text."""

    def __init__(self, max_chars: int = 8000):
        # Cap extracted text length so we don't blow up context windows
        # when this gets passed to an LLM downstream. 8000 chars is a
        # reasonable default for Milestone 1; tune later based on real
        # token budgets once the full pipeline (Research/Analysis
        # agents) is in place.
        self.max_chars = max_chars

    def scrape(self, url: str) -> ScrapedPage:
        """
        Fetch a URL and extract clean text content.

        Returns a ScrapedPage with success=False (rather than raising)
        on failure, because scraping failures for a single URL out of
        several search results shouldn't crash the whole Search Agent
        run — the agent can just skip that source and continue.
        """
        try:
            downloaded = trafilatura.fetch_url(url)
            if downloaded is None:
                return ScrapedPage(url=url, title=None, text="", success=False)

            extracted = trafilatura.extract(
                downloaded,
                include_comments=False,
                include_tables=False,
                favor_precision=True,  # prefer clean/accurate over exhaustive
            )
            metadata = trafilatura.extract_metadata(downloaded)
            title = metadata.title if metadata else None

            if not extracted:
                return ScrapedPage(url=url, title=title, text="", success=False)

            text = extracted[: self.max_chars]
            return ScrapedPage(url=url, title=title, text=text, success=True)

        except Exception:
            # Same philosophy as above: a single bad URL shouldn't
            # crash the agent. Real logging (not print) comes in
            # Phase 5.
            return ScrapedPage(url=url, title=None, text="", success=False)


if __name__ == "__main__":
    # Quick manual smoke test — run with: python -m tools.scraping.web_scraper_tool
    tool = WebScraperTool()
    page = tool.scrape("https://python.langchain.com/docs/concepts/")
    print(f"Success: {page['success']}")
    print(f"Title: {page['title']}")
    print(f"Text (first 300 chars): {page['text'][:300]}")
