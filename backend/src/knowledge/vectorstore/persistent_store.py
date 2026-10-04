"""
Persistent Vector Store — Embedding + Vector DB + Retriever stages.

PDF -> Loader -> Chunking -> [Embedding -> Vector DB -> Retriever] -> Reranker

Role: embed chunked Documents and store them in a Chroma vector
database that persists to disk, then provide similarity-search
retrieval over that store.

Why Chroma over the Milestone 1 FAISS stub:
FAISS's LangChain integration works, but defaults to in-memory —
every time your app restarts, you'd need to re-embed and re-index
every document from scratch, which is slow and burns API credits
for no reason. Chroma persists to a local directory by default, so
you embed once and reuse the index across runs. `langchain-chroma`
is also the actively maintained package, unlike `langchain-community`'s
FAISS wrapper (which is being sunset — the deprecation warning you
saw earlier).

This class replaces tools/rag/retriever_tool.py's role — that file
was Milestone 1's intentional stub and gets superseded by this one.
"""

import os
from typing import List, TypedDict
from dotenv import load_dotenv
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_core.documents import Document
from utils.retry import with_retry

load_dotenv()


class RetrievedChunk(TypedDict):
    content: str
    source: str
    score: float


class PersistentVectorStore:
    """
    Chroma-backed vector store with disk persistence.

    Usage pattern:
        store = PersistentVectorStore(persist_dir="./chroma_db")
        store.add_documents(chunks)          # embeds + persists
        results = store.similarity_search(query, k=8)
    """

    def __init__(
        self,
        persist_dir: str = "./chroma_db",
        collection_name: str = "research_knowledge_base",
        embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2",
    ):
        # Local embeddings via HuggingFace/sentence-transformers — no API
        # key, no cost. NOTE: this produces 384-dim vectors vs OpenAI's
        # 1536-dim, so any existing persist_dir built with OpenAIEmbeddings
        # is incompatible and must be deleted/rebuilt (re-run
        # add_documents on your source docs) after this change.
        self.embeddings = HuggingFaceEmbeddings(model_name=embedding_model)
        self.persist_dir = persist_dir

        # Chroma auto-loads an existing collection from persist_dir if
        # one already exists at this path, or creates a new one — no
        # separate "does it exist" check needed, Chroma handles both
        # cases transparently.
        self.store = Chroma(
            collection_name=collection_name,
            embedding_function=self.embeddings,
            persist_directory=persist_dir,
        )

    @with_retry(max_attempts=3, min_wait_seconds=1.0, max_wait_seconds=8.0)
    def add_documents(self, documents: List[Document]) -> int:
        """
        Embed and persist a list of (already-chunked) Documents.

        Returns the number of documents added. This is where the
        actual OpenAI embedding API calls happen — batched internally
        by langchain_openai, not one call per chunk.
        """
        if not documents:
            return 0
        self.store.add_documents(documents)
        return len(documents)

    @with_retry(max_attempts=3, min_wait_seconds=1.0, max_wait_seconds=8.0)
    def similarity_search(self, query: str, k: int = 8) -> List[RetrievedChunk]:
        """
        Retrieve the top-k most similar chunks for a query.

        k=8 (higher than Milestone 1's k=4) deliberately over-fetches
        here — the reranker stage downstream narrows this down to the
        truly best matches. Retrieve broad, then rerank precise is a
        standard two-stage retrieval pattern that outperforms relying
        on raw similarity search alone.
        """
        if self.store._collection.count() == 0:
            return []

        results = self.store.similarity_search_with_relevance_scores(query, k=k)
        return [
            RetrievedChunk(
                content=doc.page_content,
                source=doc.metadata.get("source", "unknown"),
                score=float(score),
            )
            for doc, score in results
        ]

    def document_count(self) -> int:
        """Useful for debugging/logging — how many chunks are indexed."""
        return self.store._collection.count()


if __name__ == "__main__":
    # Quick manual smoke test — run with: python -m knowledge.vectorstore.persistent_store
    store = PersistentVectorStore(persist_dir="./test_chroma_db")

    docs = [
        Document(
            page_content="LangGraph is a library for building stateful multi-agent apps.",
            metadata={"source": "test_doc_1"},
        ),
        Document(
            page_content="Chroma is an open-source embedding database with persistence.",
            metadata={"source": "test_doc_2"},
        ),
    ]

    added = store.add_documents(docs)
    print(f"Added {added} documents. Total in store: {store.document_count()}")

    results = store.similarity_search("What is LangGraph?", k=2)
    for r in results:
        print(f"[{r['score']:.3f}] {r['source']}: {r['content'][:80]}")
