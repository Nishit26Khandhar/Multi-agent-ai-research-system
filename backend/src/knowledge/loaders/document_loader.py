"""
Document Loader — first stage of the Knowledge Layer.

PDF -> [Loader] -> Chunking -> Embedding -> Vector DB -> Retriever -> Reranker

Role: take a raw file on disk and turn it into LangChain Document
objects (page_content + metadata), ready for the chunking stage.

Why a dedicated loader module instead of just calling a library
function inline wherever we need it: as this project grows, you'll
want to ingest more than PDFs — Word docs, plain text notes, scraped
web pages saved to disk, etc. Centralizing "file -> Document list"
here means the chunker/embedder/vector store never need to know or
care what the original file format was — they just consume a uniform
list of Documents. This is the same single-responsibility principle
used throughout the tool/agent layers.
"""

import os
from typing import List
from langchain_core.documents import Document
from langchain_community.document_loaders import PyPDFLoader, TextLoader


class DocumentLoader:
    """Loads PDF and plain-text files into LangChain Document objects."""

    SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md"}

    def load_file(self, file_path: str) -> List[Document]:
        """
        Load a single file and return a list of Documents.

        For PDFs, PyPDFLoader returns one Document per page — this is
        useful because page-level metadata (page number) carries
        through to citations later. For .txt/.md, TextLoader returns
        a single Document for the whole file.

        Raises a clear error for unsupported file types rather than
        silently failing or guessing — ingestion failures should be
        loud, since a silently-skipped document means gaps in your
        knowledge base that are hard to notice later.
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")

        ext = os.path.splitext(file_path)[1].lower()
        if ext not in self.SUPPORTED_EXTENSIONS:
            raise ValueError(
                f"Unsupported file type '{ext}' for {file_path}. "
                f"Supported: {sorted(self.SUPPORTED_EXTENSIONS)}"
            )

        if ext == ".pdf":
            loader = PyPDFLoader(file_path)
        else:
            loader = TextLoader(file_path, encoding="utf-8")

        docs = loader.load()

        # Tag every document with its originating filename — this
        # becomes the `source` field used for citations downstream,
        # same pattern as source_url in SearchResult (state.py).
        filename = os.path.basename(file_path)
        for doc in docs:
            doc.metadata["source"] = filename

        return docs

    def load_directory(self, dir_path: str) -> List[Document]:
        """
        Load every supported file in a directory (non-recursive).

        Skips unsupported/unreadable files with a printed warning
        rather than crashing the whole batch — one bad file in a
        folder of 50 PDFs shouldn't block ingesting the other 49.
        Proper structured logging replaces these prints in Phase 5.
        """
        if not os.path.isdir(dir_path):
            raise NotADirectoryError(f"Not a directory: {dir_path}")

        all_docs: List[Document] = []
        for filename in sorted(os.listdir(dir_path)):
            file_path = os.path.join(dir_path, filename)
            if not os.path.isfile(file_path):
                continue

            ext = os.path.splitext(filename)[1].lower()
            if ext not in self.SUPPORTED_EXTENSIONS:
                continue  # silently skip non-document files (e.g. .DS_Store)

            try:
                all_docs.extend(self.load_file(file_path))
            except Exception as e:
                print(f"[DocumentLoader] Skipping '{filename}': {e}")

        return all_docs


if __name__ == "__main__":
    # Quick manual smoke test — run with: python -m knowledge.loaders.document_loader
    # Point this at a real PDF or .txt file you have locally to test.
    import sys

    if len(sys.argv) < 2:
        print("Usage: python -m knowledge.loaders.document_loader <path_to_file>")
    else:
        loader = DocumentLoader()
        docs = loader.load_file(sys.argv[1])
        print(f"Loaded {len(docs)} document(s)")
        for d in docs[:2]:
            print(f"--- source: {d.metadata.get('source')} ---")
            print(d.page_content[:300])
