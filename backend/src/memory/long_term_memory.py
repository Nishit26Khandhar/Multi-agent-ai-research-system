"""
Long-Term Memory — semantic search over ALL past research, across
every session.

Role: before researching a new query, check whether something very
similar has already been researched before — if so, surface that
prior report so the system (or Report Agent) can reuse/reference it
rather than redoing identical work from scratch.

Why this is a SEPARATE component from SessionManager's short-term
memory: short-term memory is scoped to one conversation (bounded,
recent, sequential). Long-term memory is scoped to the system's
entire research history (unbounded, retrieved by semantic similarity,
not recency). A follow-up in the same session needs short-term
memory; "have we ever looked into this before, maybe weeks ago in a
different session" needs long-term memory. Different retrieval
patterns, different lifetimes — hence different components, same
single-responsibility principle used throughout this system.

Why reuse Chroma (not a new storage technology): this is
conceptually the same problem as the Knowledge Layer — semantic
retrieval over embedded text — just a different collection storing
past reports instead of ingested documents. Reusing the same
underlying pattern (rather than introducing a different vector store
just for memory) keeps the system's mental model simpler.
"""

import os
from typing import TypedDict
from dotenv import load_dotenv
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_core.documents import Document
from utils.retry import with_retry
from utils.logging_config import get_logger

load_dotenv()
logger = get_logger(__name__)


class PastResearch(TypedDict):
    query: str
    report: str
    similarity_score: float


class LongTermMemory:
    """Stores and semantically retrieves past research reports."""

    def __init__(
        self,
        persist_dir: str = "./long_term_memory_db",
        embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2",
        relevance_threshold: float = 0.75,
    ):
        # Local HuggingFace embeddings — free, no API key. Note: 384-dim
        # vs OpenAI's 1536-dim, so an existing persist_dir built with
        # OpenAIEmbeddings must be deleted/rebuilt after this change.
        self.embeddings = HuggingFaceEmbeddings(model_name=embedding_model)
        self.store = Chroma(
            collection_name="long_term_research_memory",
            embedding_function=self.embeddings,
            persist_directory=persist_dir,
        )
        # Only surface past research if it's genuinely similar — a
        # loosely related past query isn't useful context and could
        # actively mislead the current research if treated as
        # relevant precedent. 0.75 is a reasonably strict starting
        # threshold; tune based on real usage patterns.
        self.relevance_threshold = relevance_threshold

    @with_retry(max_attempts=3, min_wait_seconds=1.0, max_wait_seconds=8.0)
    def store_research(self, query: str, report: str) -> None:
        """
        Save a completed piece of research for future semantic
        retrieval. Called once per completed query, after the final
        report is generated.
        """
        doc = Document(
            page_content=query,  # embed the QUERY, not the report —
            # we're matching future queries against past queries,
            # which is a much more direct semantic match than
            # matching a future query against a whole past report.
            metadata={"report": report, "original_query": query},
        )
        self.store.add_documents([doc])
        logger.info(f"Stored research in long-term memory: '{query[:60]}...'")

    @with_retry(max_attempts=3, min_wait_seconds=1.0, max_wait_seconds=8.0)
    def find_similar_past_research(self, query: str, k: int = 2) -> list[PastResearch]:
        """
        Check whether similar research has been done before.

        Returns only matches above relevance_threshold — an empty
        list means "nothing similar enough was found," which is the
        common case and totally fine, not an error.
        """
        if self.store._collection.count() == 0:
            return []

        results = self.store.similarity_search_with_relevance_scores(query, k=k)

        matches: list[PastResearch] = []
        for doc, score in results:
            if score >= self.relevance_threshold:
                matches.append(
                    PastResearch(
                        query=doc.metadata["original_query"],
                        report=doc.metadata["report"],
                        similarity_score=float(score),
                    )
                )
        return matches


if __name__ == "__main__":
    # Quick manual smoke test — run with: python -m memory.long_term_memory
    # Uses local HuggingFace embeddings — no API key needed.
    memory = LongTermMemory(persist_dir="./test_long_term_memory_db")

    memory.store_research(
        query="What is LangGraph?",
        report="LangGraph is a library for building stateful multi-agent LLM apps.",
    )

    # A near-duplicate query should surface the stored research
    matches = memory.find_similar_past_research("Tell me about LangGraph")
    print(f"Found {len(matches)} similar past research item(s):")
    for m in matches:
        print(f"  [{m['similarity_score']:.2f}] {m['query']} -> {m['report'][:80]}")
