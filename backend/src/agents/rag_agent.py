"""
RAG Agent

Role: Retrieve from the vector database, combine retrieved context —
this agent owns the full Knowledge Layer pipeline and exposes a
simple interface to the graph: give it documents to ingest, give it
a query to retrieve context for.

This agent orchestrates four single-purpose components (same pattern
as SearchAgent orchestrating WebSearchTool + WebScraperTool):
  - DocumentLoader   (knowledge/loaders)
  - TextChunker      (knowledge/chunking)
  - PersistentVectorStore (knowledge/vectorstore)
  - Reranker         (knowledge/reranker)

Why this lives as an "agent" and not just a bigger tool: unlike the
individual knowledge/ components, this makes policy decisions (how
many candidates to retrieve before reranking, how many to keep after)
and will eventually make LLM-driven decisions too (e.g. "is this
retrieved context actually relevant enough to use?" in a later
hardening pass). That reasoning-adjacent responsibility is what
separates an agent from a tool in this system's architecture.
"""

import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from knowledge.loaders.document_loader import DocumentLoader
from knowledge.chunking.text_chunker import TextChunker
from knowledge.vectorstore.persistent_store import PersistentVectorStore
from knowledge.reranker.reranker import Reranker


class RAGAgent:
    """
    Orchestrates ingestion (load -> chunk -> embed -> store) and
    retrieval (similarity search -> rerank) over a persistent
    knowledge base.
    """

    def __init__(
        self,
        persist_dir: str = "./chroma_db",
        retrieve_k: int = 8,
        rerank_top_n: int = 4,
    ):
        self.loader = DocumentLoader()
        self.chunker = TextChunker()
        self.store = PersistentVectorStore(persist_dir=persist_dir)
        self.reranker = Reranker()

        # Retrieve broad (k=8), rerank precise (top_n=4) — see
        # reranker.py for why this two-stage pattern beats relying
        # on raw similarity search alone.
        self.retrieve_k = retrieve_k
        self.rerank_top_n = rerank_top_n

    def ingest_file(self, file_path: str) -> int:
        """
        Full ingestion pipeline for one file: load -> chunk -> embed
        -> persist. Returns the number of chunks added.

        This is a one-time (or occasional) operation — you'd call
        this to build up your knowledge base, not on every query.
        """
        documents = self.loader.load_file(file_path)
        chunks = self.chunker.chunk_documents(documents)
        return self.store.add_documents(chunks)

    def ingest_directory(self, dir_path: str) -> int:
        """Same as ingest_file but for every supported file in a folder."""
        documents = self.loader.load_directory(dir_path)
        chunks = self.chunker.chunk_documents(documents)
        return self.store.add_documents(chunks)

    def retrieve_context(self, query: str) -> list[dict]:
        """
        Retrieve and rerank the most relevant chunks for a query.

        Returns a list of dicts with "content", "source", and
        "rerank_score" — this is what the Report Agent will consume
        alongside web search_results.

        Fails soft (empty list) if the knowledge base has nothing
        indexed yet — same philosophy as the rest of the system:
        an empty knowledge base shouldn't crash the graph, it should
        just mean the Report Agent has less context to work with.
        """
        if self.store.document_count() == 0:
            return []

        candidates = self.store.similarity_search(query, k=self.retrieve_k)
        if not candidates:
            return []

        return self.reranker.rerank(query, candidates, top_n=self.rerank_top_n)


if __name__ == "__main__":
    # Quick manual smoke test — run with: python -m agents.rag_agent
    # Uses local HuggingFace embeddings — no API key needed.
    agent = RAGAgent(persist_dir="./test_chroma_db")

    # Simulate ingesting by adding a fake file's worth of content directly
    # via the store, to avoid needing a real PDF for this smoke test.
    from langchain_core.documents import Document

    chunks = agent.chunker.chunk_documents(
        [
            Document(
                page_content="LangGraph is a library for building stateful, "
                "multi-actor applications with LLMs, built on top of LangChain.",
                metadata={"source": "test.txt"},
            )
        ]
    )
    agent.store.add_documents(chunks)

    results = agent.retrieve_context("What is LangGraph?")
    for r in results:
        print(f"[{r['rerank_score']:.3f}] {r['source']}: {r['content'][:100]}")
