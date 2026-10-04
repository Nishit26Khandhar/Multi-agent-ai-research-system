"""
Citation Agent

Role: Generate references, format citations, attach evidence.

Takes all the sources actually used (web search results + knowledge
base chunks) and produces a clean, formatted reference list. This
runs late in the pipeline — after Analysis, Verification, and Critic
— because citations should reflect the evidence that survived
scrutiny, not just everything that was originally gathered.

Why this is rule-based/formatting-driven rather than another LLM
reasoning call for the core logic: unlike Analysis/Verification/
Critic, citation formatting doesn't require judgment — it's a
deterministic transformation (source metadata -> formatted string).
We use plain Python for the actual formatting (fast, free, perfectly
consistent) and only reach for the LLM to write a short one-line
description of each source's relevance, which is a genuinely
generative task. This keeps citation formatting cheap and reliable
rather than paying for an LLM call to do something a for-loop does
better.
"""

import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from graph.state import SearchResult, RAGChunk
from utils.retry import with_retry

load_dotenv()

CITATION_DESCRIPTION_PROMPT = """You write one-line descriptions of what a \
source contributed to a research answer.

Given a research question and a single source's content, write ONE short \
sentence (under 20 words) describing what that specific source contributed. \
Be specific, not generic. Respond with ONLY the sentence, nothing else.
"""

# Batched version: describes every source in ONE call instead of one call
# per source. Added after production logs showed the original per-source
# loop firing many Groq calls back-to-back (one per unique source) right
# when the pipeline was already under rate-limit pressure from upstream
# agents — this was the single biggest contributor to hitting Groq's
# free-tier rate limit. Batching turns N calls into 1 for this agent.
CITATION_DESCRIPTIONS_BATCH_PROMPT = """You write one-line descriptions of \
what each source contributed to a research answer.

You will be given a research question and a numbered list of sources with \
their content. For EACH source, write ONE short sentence (under 20 words) \
describing what that specific source contributed. Be specific, not generic.

Respond with EXACTLY one line per source, in the same order, in this format:
1. <description>
2. <description>
...

No preamble, no extra commentary, no markdown — only the numbered list, \
exactly one line per source given.
"""


class CitationAgent:
    """Formats a reference list from the sources actually used."""

    def __init__(self, model: str = "openai/gpt-oss-120b", temperature: float = 0.3):
        api_key = os.environ.get("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY not found in environment.")
        self.llm = ChatOpenAI(
            model=model,
            temperature=temperature,
            api_key=api_key,
            base_url="https://api.groq.com/openai/v1",
        )

    # Widened from (3 attempts, 1-8s) — see analysis_agent.py for why.
    @with_retry(max_attempts=5, min_wait_seconds=5.0, max_wait_seconds=60.0)
    def _describe_source(self, original_query: str, content: str) -> str:
        """
        One short LLM call for a single source's relevance description.

        Kept as a fallback path (used only if batch parsing fails, see
        _describe_sources_batch below) rather than the default — calling
        this once per source is what caused the original rate-limit burst.
        """
        response = self.llm.invoke(
            [
                SystemMessage(content=CITATION_DESCRIPTION_PROMPT),
                HumanMessage(
                    content=f"Research question: {original_query}\n\nSource content: {content[:800]}"
                ),
            ]
        )
        return response.content.strip()

    @with_retry(max_attempts=5, min_wait_seconds=5.0, max_wait_seconds=60.0)
    def _describe_sources_batch(
        self, original_query: str, contents: list[str]
    ) -> list[str]:
        """
        Describe ALL sources in a single Groq call instead of one call per
        source. Falls back to a generic placeholder per source (not to the
        old per-source-call loop) if the model's numbered-list output can't
        be cleanly parsed — a fallback that made more Groq calls would
        defeat the entire point of batching under rate-limit pressure.
        """
        if not contents:
            return []

        numbered_block = "\n\n".join(
            f"{i+1}. {content[:600]}" for i, content in enumerate(contents)
        )
        user_message = f"Research question: {original_query}\n\nSources:\n{numbered_block}"

        response = self.llm.invoke(
            [
                SystemMessage(content=CITATION_DESCRIPTIONS_BATCH_PROMPT),
                HumanMessage(content=user_message),
            ]
        )
        raw_lines = [
            line.strip() for line in response.content.strip().split("\n") if line.strip()
        ]

        descriptions: list[str] = []
        for line in raw_lines:
            # Strip a leading "N." or "N)" numbering prefix if present.
            stripped = line
            for sep in [". ", ") "]:
                if sep in line[:5]:
                    stripped = line.split(sep, 1)[1].strip()
                    break
            descriptions.append(stripped)

        if len(descriptions) != len(contents):
            # Parsing mismatch — fail soft with generic placeholders
            # rather than falling back to N individual Groq calls.
            return ["Source relevant to the research question." for _ in contents]

        return descriptions

    def generate_citations(
        self,
        original_query: str,
        search_results: list[SearchResult],
        rag_context: list[RAGChunk],
    ) -> str:
        """
        Produce a formatted reference list covering all sources used.

        Deduplicates web sources by URL (a source may appear multiple
        times if it answered multiple subtasks) — each unique source
        gets exactly one citation entry, not one per subtask hit.

        Describes every deduplicated source in ONE batched Groq call
        (see _describe_sources_batch) rather than one call per source —
        this used to be the biggest source of Groq rate-limit pressure
        in the pipeline when there were several unique sources.
        """
        # --- Deduplicate first, so we know exactly what needs describing ---
        seen_urls = set()
        unique_web: list[SearchResult] = []
        for r in search_results:
            if r["source_url"] in seen_urls:
                continue
            seen_urls.add(r["source_url"])
            unique_web.append(r)

        seen_sources = set()
        unique_kb: list[RAGChunk] = []
        for c in rag_context:
            if c["source"] in seen_sources:
                continue
            seen_sources.add(c["source"])
            unique_kb.append(c)

        if not unique_web and not unique_kb:
            return "## References\n\n(No sources to cite — no evidence was gathered.)"

        # --- One batched call covering every source, web + KB together ---
        all_contents = [r["content"] for r in unique_web] + [c["content"] for c in unique_kb]
        all_descriptions = self._describe_sources_batch(original_query, all_contents)
        web_descriptions = all_descriptions[: len(unique_web)]
        kb_descriptions = all_descriptions[len(unique_web) :]

        lines = ["## References\n"]

        for i, r in enumerate(unique_web, start=1):
            lines.append(f"[W{i}] {r['title']} — {r['source_url']}")
            lines.append(f"     {web_descriptions[i - 1]}")

        for i, c in enumerate(unique_kb, start=1):
            lines.append(f"[KB{i}] {c['source']} (internal knowledge base)")
            lines.append(f"      {kb_descriptions[i - 1]}")

        return "\n".join(lines)


if __name__ == "__main__":
    # Quick manual smoke test — run with: python -m agents.citation_agent
    fake_search = [
        SearchResult(
            subtask="LangGraph overview",
            source_url="https://langchain-ai.github.io/langgraph/",
            title="LangGraph Docs",
            content="LangGraph is a library for building stateful, multi-actor "
                    "applications with LLMs.",
            raw_snippet="",
        )
    ]
    agent = CitationAgent()
    print(agent.generate_citations("What is LangGraph?", fake_search, []))
