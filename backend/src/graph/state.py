"""
Shared state schema for the Multi-Agent Research System.

Every node in the LangGraph workflow reads from and writes to this
single state object. This is the contract between agents — it's the
most important file in the system because every agent, tool, and
node we add later has to agree on this shape.

Design choice: we use a TypedDict (not a Pydantic BaseModel) because
LangGraph's StateGraph is built around TypedDict + reducer functions.
Pydantic models work too, but TypedDict is the more idiomatic/lighter
choice for LangGraph state and avoids serialization overhead on every
node transition.
"""

from typing import TypedDict, List, Optional, Annotated
import operator


class SearchResult(TypedDict):
    """A single piece of evidence gathered by the Search Agent."""
    subtask: str          # which subtask this result answers
    source_url: str        # where it came from
    title: str              # page/article title
    content: str            # scraped/extracted text (may be truncated)
    raw_snippet: str        # short snippet from the search engine itself


class RAGChunk(TypedDict):
    """A single piece of context retrieved from the knowledge base."""
    content: str
    source: str
    rerank_score: float


class ResearchState(TypedDict):
    """
    The single shared state object passed between every node
    in the graph.

    Fields use `Annotated[..., operator.add]` where multiple nodes
    (or parallel branches) may each contribute items to a list —
    LangGraph uses that reducer to merge contributions instead of
    overwriting them. Plain fields are overwritten by whichever node
    sets them last.
    """

    # ---- Input ----
    original_query: str

    # ---- Planner Agent output ----
    subtasks: List[str]

    # ---- Search Agent output ----
    # Annotated with operator.add so that if we later run search
    # subtasks in parallel (Phase 5: parallel execution), each
    # branch's results get appended rather than clobbering each other.
    search_results: Annotated[List[SearchResult], operator.add]

    # ---- RAG Agent output (Milestone 2) ----
    # Context retrieved from the persistent knowledge base, reranked
    # for relevance. Kept separate from search_results (rather than
    # merged into one list) because the two have different
    # provenance — live web vs. your indexed knowledge base — and
    # the Report Agent benefits from knowing which is which when
    # weighing evidence.
    rag_context: List[RAGChunk]

    # ---- Analysis Agent output (Milestone 3) ----
    analysis: Optional[str]

    # ---- Verification Agent output (Milestone 3) ----
    verification: Optional[str]

    # ---- Routing state (Milestone 4) ----
    # confidence_level is parsed out of `verification`'s text by
    # graph/routing.py's parse_confidence_level(), so the conditional
    # edge function has a clean value to check rather than re-parsing
    # text itself. retry_count tracks how many times we've looped
    # back to Search due to LOW confidence, capped by
    # routing.MAX_VERIFICATION_RETRIES.
    confidence_level: Optional[str]
    retry_count: int

    # ---- Critic Agent output (Milestone 3) ----
    critique: Optional[str]

    # ---- Citation Agent output (Milestone 3) ----
    citations: Optional[str]

    # ---- Report Agent output ----
    final_report: Optional[str]

    # ---- Human approval gate (Milestone 4) ----
    # Set by human_approval_node. None until that node runs. True/False
    # after a human has responded. See workflow.py for when this gate
    # is actually invoked (only when confidence is still LOW after
    # retries are exhausted — not on every run).
    human_approved: Optional[bool]

    # ---- Control / observability fields ----
    current_step: str                  # name of the node currently executing
    errors: Annotated[List[str], operator.add]   # non-fatal errors collected along the way
