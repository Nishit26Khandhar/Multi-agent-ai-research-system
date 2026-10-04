"""
Reranker — final stage of the Knowledge Layer.

PDF -> Loader -> Chunking -> Embedding -> Vector DB -> Retriever -> [Reranker]

Role: take the broad set of chunks returned by similarity search and
re-score them with a more accurate (but slower) model, returning only
the truly best matches in the right order.

Why we need this as a separate stage, not just "retrieve more chunks":
Vector similarity search (embeddings + cosine distance) is fast but
approximate — it's good at finding chunks that are broadly *topically*
related, but not always great at judging which chunk actually *best
answers* the specific query. A cross-encoder reranker looks at the
query and each candidate chunk *together* (not as separate embeddings)
and scores relevance much more precisely. It's too slow to run over
your whole vector DB, but very fast over the ~8 candidates similarity
search already narrowed things down to. This retrieve-broad-then-
rerank-precise pattern is standard in production RAG systems.

Why a local cross-encoder instead of a paid reranking API (e.g. Cohere
Rerank): zero additional API cost or credits needed — it runs on CPU
via sentence-transformers, entirely offline after the model downloads
once. Good default given you're managing OpenAI credit usage already.
"""

from typing import List, TypedDict
from sentence_transformers import CrossEncoder


class RerankedChunk(TypedDict):
    content: str
    source: str
    rerank_score: float


class Reranker:
    """
    Cross-encoder reranker using a local sentence-transformers model.

    Model choice: cross-encoder/ms-marco-MiniLM-L-6-v2 — a small,
    fast model (~80MB) specifically trained for query-passage
    relevance ranking (MS MARCO passage ranking task). Good accuracy
    for its size, runs quickly on CPU, no GPU required.
    """

    def __init__(self, model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"):
        # Model downloads and caches locally on first use (via
        # huggingface_hub) — first run will be slower than
        # subsequent ones.
        self.model = CrossEncoder(model_name)

    def rerank(
        self, query: str, chunks: List[dict], top_n: int = 4
    ) -> List[RerankedChunk]:
        """
        Rerank a list of retrieved chunks against the query, return
        the top_n best.

        `chunks` expects dicts with at least "content" and "source"
        keys — matches the RetrievedChunk shape from
        persistent_store.py, so this slots directly after
        similarity_search() with no reshaping needed.

        top_n=4 (lower than the k=8 we retrieved) — this is the
        actual number of chunks that get passed to the Report Agent
        as context. Narrowing from 8 to 4 keeps the LLM's context
        focused on the best evidence instead of diluted by
        mediocre-but-topically-related matches.
        """
        if not chunks:
            return []

        # CrossEncoder expects (query, passage) pairs.
        pairs = [(query, chunk["content"]) for chunk in chunks]
        scores = self.model.predict(pairs)

        scored_chunks = [
            RerankedChunk(
                content=chunk["content"],
                source=chunk["source"],
                rerank_score=float(score),
            )
            for chunk, score in zip(chunks, scores)
        ]

        # Sort descending by rerank score (higher = more relevant)
        # and keep only the top_n.
        scored_chunks.sort(key=lambda c: c["rerank_score"], reverse=True)
        return scored_chunks[:top_n]


if __name__ == "__main__":
    # Quick manual smoke test — run with: python -m knowledge.reranker.reranker
    # No API key needed — this runs entirely locally.
    reranker = Reranker()

    fake_chunks = [
        {"content": "LangGraph is a library for stateful multi-agent LLM apps.", "source": "doc1"},
        {"content": "The weather today is sunny with a high of 75 degrees.", "source": "doc2"},
        {"content": "LangGraph extends LangChain with support for cyclic graphs and agent loops.", "source": "doc3"},
    ]

    results = reranker.rerank("What is LangGraph used for?", fake_chunks, top_n=2)
    for r in results:
        print(f"[{r['rerank_score']:.3f}] {r['source']}: {r['content']}")
