"""
RAG Retriever Tool — minimal FAISS-backed retriever.

Milestone 1 scope: this is intentionally a STUB compared to the full
Phase 2 Knowledge Layer (PDF loader -> chunking -> embedding -> vector
DB -> retriever -> reranker). Here we just need the graph *shape* to
be correct — a node that can take a query and return relevant chunks
from *some* vector store — so the Planner -> Search -> RAG -> Report
flow is provable end-to-end.

In Milestone 2, this gets replaced/extended with the real pipeline
from your existing agentic RAG assistant project: proper document
loaders, chunking strategy, persistent vector store (not in-memory),
and a reranker stage. Swapping it in later is safe because every other
agent talks to this tool only through `.retrieve(query)` — the
interface is stable even when the internals change.

Why FAISS (in-memory) for Milestone 1 specifically:
- Zero infra to stand up (no Docker, no external service) — keeps this
  milestone fast to run and test.
- LangChain has a first-class FAISS integration, so swapping to
  Chroma/Pinecone/Weaviate later is a one-line change, not a rewrite.
"""

import os
from typing import List, TypedDict
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document


class RetrievedChunk(TypedDict):
    content: str
    source: str
    score: float


class RAGRetrieverTool:
    """
    Minimal retriever: seed it with documents, query it for relevant
    chunks. No chunking/loader logic yet — Milestone 1 assumes
    pre-split text is handed in. Full ingestion pipeline is Phase 2.
    """

    def __init__(self, embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"):
        # Local embeddings via HuggingFace/sentence-transformers — no API
        # key needed, runs on-device. Groq (used for the LLM calls) has
        # no embeddings endpoint, so this stays local instead of adding
        # a second paid provider.
        self.embeddings = HuggingFaceEmbeddings(model_name=embedding_model)
        self.vector_store: FAISS | None = None

    def index_documents(self, texts: List[str], sources: List[str]) -> None:
        """
        Build (or rebuild) the in-memory FAISS index from raw text
        chunks. `sources` must be the same length as `texts` — one
        source label per chunk, used for citation later.

        Milestone 1 note: no chunking happens here — pass in
        already-reasonably-sized text chunks (e.g. scraped article
        text, capped at ~8000 chars by the scraper tool). Real
        recursive/semantic chunking is Phase 2 scope.
        """
        if len(texts) != len(sources):
            raise ValueError("texts and sources must be the same length")

        docs = [
            Document(page_content=text, metadata={"source": source})
            for text, source in zip(texts, sources)
        ]
        self.vector_store = FAISS.from_documents(docs, self.embeddings)

    def retrieve(self, query: str, k: int = 4) -> List[RetrievedChunk]:
        """
        Retrieve the top-k most relevant chunks for a query.

        No reranker yet (Phase 2 adds that) — this returns raw
        similarity-ranked results straight from FAISS.
        """
        if self.vector_store is None:
            # Fail soft: an empty index (e.g. nothing scraped yet)
            # shouldn't crash the graph — the RAG Agent should just
            # get an empty context and the Report Agent can note that.
            return []

        results = self.vector_store.similarity_search_with_score(query, k=k)
        return [
            RetrievedChunk(
                content=doc.page_content,
                source=doc.metadata.get("source", "unknown"),
                score=float(score),
            )
            for doc, score in results
        ]


if __name__ == "__main__":
    # Quick manual smoke test — run with: python -m tools.rag.retriever_tool
    tool = RAGRetrieverTool()
    tool.index_documents(
        texts=[
            "LangGraph is a library for building stateful, multi-agent applications with LLMs.",
            "FAISS is a library for efficient similarity search over dense vectors.",
        ],
        sources=["langgraph_docs", "faiss_docs"],
    )
    for chunk in tool.retrieve("How do I build a multi-agent app?"):
        print(f"[{chunk['score']:.3f}] {chunk['source']}: {chunk['content'][:80]}")
