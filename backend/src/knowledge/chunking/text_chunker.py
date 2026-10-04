"""
Text Chunker — second stage of the Knowledge Layer.

PDF -> Loader -> [Chunking] -> Embedding -> Vector DB -> Retriever -> Reranker

Role: split loaded Documents (which can be a whole page or whole file)
into smaller, semantically coherent chunks sized appropriately for
embedding and retrieval.

Why chunking matters (not just an implementation detail): embedding
models and retrieval work best on focused chunks, not whole documents.
Too large -> retrieval pulls back mostly-irrelevant text alongside the
relevant sentence, diluting context and wasting tokens. Too small ->
you lose surrounding context needed to understand the chunk. Chunk
size and overlap are genuinely a tuning decision, not a "set and
forget" default — the values below are reasonable starting points,
not final.
"""

from typing import List
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter


class TextChunker:
    """
    Splits Documents into overlapping chunks using LangChain's
    RecursiveCharacterTextSplitter.

    Why RecursiveCharacterTextSplitter specifically: it tries to split
    on paragraph breaks first, then sentences, then words — only
    falling back to a hard character cut as a last resort. This keeps
    chunks semantically coherent instead of cutting mid-sentence,
    which matters for both embedding quality and readability if a
    chunk is later shown to the user as a citation.
    """

    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 150):
        """
        chunk_size=1000 chars (~200-250 tokens): small enough for
        focused retrieval, large enough to retain context.

        chunk_overlap=150 chars: chunks share a bit of boundary text
        so a fact split across a chunk boundary isn't lost entirely
        from either side. ~15% overlap is a common reasonable default.

        Both are constructor params (not hardcoded) specifically so
        Phase 6 evaluation can experiment with different values and
        measure the effect on retrieval precision/recall.
        """
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""],
        )

    def chunk_documents(self, documents: List[Document]) -> List[Document]:
        """
        Split a list of Documents into chunks.

        Metadata (including `source` set by DocumentLoader) is
        automatically propagated to every chunk by LangChain's
        splitter — so citations still work after chunking without
        any extra code here.
        """
        if not documents:
            return []
        return self.splitter.split_documents(documents)


if __name__ == "__main__":
    # Quick manual smoke test — run with: python -m knowledge.chunking.text_chunker
    sample_doc = Document(
        page_content=(
            "LangGraph is a library for building stateful, multi-actor "
            "applications with LLMs. It extends LangChain by allowing you "
            "to define cyclic graphs, which are often needed for agent "
            "runtimes.\n\n"
            "Unlike a simple chain, a graph can loop back to earlier "
            "nodes, making it well suited for agentic workflows where "
            "the number of steps isn't known in advance."
        ),
        metadata={"source": "langgraph_intro.txt"},
    )

    chunker = TextChunker(chunk_size=100, chunk_overlap=20)
    chunks = chunker.chunk_documents([sample_doc])
    print(f"Split into {len(chunks)} chunks:")
    for i, c in enumerate(chunks, 1):
        print(f"\n--- Chunk {i} (source: {c.metadata['source']}) ---")
        print(c.page_content)
