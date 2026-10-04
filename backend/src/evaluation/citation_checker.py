"""
Citation Accuracy Checker — Phase 6.3.

Role: verify that every source referenced in the Citation Agent's
output actually corresponds to a real piece of evidence that was
gathered (search_results / rag_context) — catching the specific
failure mode where an LLM hallucinates a source URL or misattributes
content to the wrong source.

Why this is rule-based, not LLM-judged: unlike faithfulness/relevance
(which require semantic judgment — RAGAS's job in evaluation/
ragas_eval.py), "does this URL appear in our gathered evidence" is a
literal, checkable fact. Using deterministic string matching here is
both more reliable AND free — no LLM-as-judge call needed, which
means this metric is fully testable right now regardless of your
OpenAI credit situation.
"""

import re
from typing import TypedDict
from graph.state import SearchResult, RAGChunk
from utils.logging_config import get_logger

logger = get_logger(__name__)


class CitationCheckResult(TypedDict):
    total_citations_found: int
    verified_citations: int
    unverified_citations: list[str]
    accuracy: float


def check_citation_accuracy(
    citations_text: str,
    search_results: list[SearchResult],
    rag_context: list[RAGChunk],
) -> CitationCheckResult:
    """
    Parse URLs and knowledge-base source names out of the Citation
    Agent's formatted output, and check each one against the actual
    evidence that was gathered.

    A citation is "verified" if its URL (for web sources) or its
    source name (for knowledge-base sources) genuinely appears in
    search_results/rag_context. Anything else is flagged as
    unverified — this is the concrete signal for "citation
    accuracy" / hallucinated-source detection from your roadmap.
    """
    known_urls = {r["source_url"] for r in search_results}
    known_kb_sources = {c["source"] for c in rag_context}

    # Extract URLs from the citation text — citations are formatted
    # as "[W1] Title — https://..." per citation_agent.py's output,
    # so a simple URL regex catches every web citation reliably.
    url_pattern = re.compile(r"https?://[^\s\)]+")
    cited_urls = set(url_pattern.findall(citations_text))

    # Extract KB source references — formatted as "[KB1] filename.pdf
    # (internal knowledge base)" per citation_agent.py.
    kb_pattern = re.compile(r"\[KB\d+\]\s+([^\(]+?)\s*\(internal knowledge base\)")
    cited_kb_sources = {m.strip() for m in kb_pattern.findall(citations_text)}

    unverified: list[str] = []
    verified_count = 0

    for url in cited_urls:
        if url in known_urls:
            verified_count += 1
        else:
            unverified.append(url)
            logger.warning(f"Unverified citation URL (possible hallucination): {url}")

    for source in cited_kb_sources:
        if source in known_kb_sources:
            verified_count += 1
        else:
            unverified.append(source)
            logger.warning(f"Unverified KB citation (possible hallucination): {source}")

    total = len(cited_urls) + len(cited_kb_sources)
    accuracy = verified_count / total if total > 0 else 1.0  # no citations = vacuously accurate

    return CitationCheckResult(
        total_citations_found=total,
        verified_citations=verified_count,
        unverified_citations=unverified,
        accuracy=round(accuracy, 2),
    )


if __name__ == "__main__":
    # Quick manual smoke test — run with: python -m evaluation.citation_checker
    # No API key needed — pure string matching.
    fake_search_results = [
        SearchResult(
            subtask="LangGraph overview",
            source_url="https://langchain-ai.github.io/langgraph/",
            title="LangGraph Docs",
            content="...",
            raw_snippet="",
        )
    ]
    fake_rag_context = [
        RAGChunk(content="...", source="internal_notes.pdf", rerank_score=0.9)
    ]

    # Case 1: all citations are real
    good_citations = (
        "## References\n\n"
        "[W1] LangGraph Docs — https://langchain-ai.github.io/langgraph/\n"
        "     Official documentation.\n"
        "[KB1] internal_notes.pdf (internal knowledge base)\n"
        "      Internal analysis."
    )
    result = check_citation_accuracy(good_citations, fake_search_results, fake_rag_context)
    print("Case 1 (all real):", result)
    assert result["accuracy"] == 1.0

    # Case 2: one hallucinated URL that was never actually gathered
    bad_citations = (
        "## References\n\n"
        "[W1] LangGraph Docs — https://langchain-ai.github.io/langgraph/\n"
        "     Official documentation.\n"
        "[W2] Fake Source — https://this-was-never-searched.com/fake\n"
        "     Made up citation."
    )
    result = check_citation_accuracy(bad_citations, fake_search_results, fake_rag_context)
    print("Case 2 (one hallucinated):", result)
    assert result["accuracy"] == 0.5
    assert "https://this-was-never-searched.com/fake" in result["unverified_citations"]

    print("\nAll citation accuracy assertions passed.")
