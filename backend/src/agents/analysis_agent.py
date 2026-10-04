"""
Analysis Agent

Role: Compare findings, detect patterns, produce insights.

This is the first synthesis pass over raw evidence — it takes
everything gathered by Search and RAG (still just a pile of
disconnected chunks/snippets at this point) and organizes it into
structured insight: what do these sources agree on, where do they
differ, what themes or patterns emerge across them.

Why this is separate from Report Agent: Report Agent's job (later in
the pipeline) is to write a polished, user-facing answer. Analysis
Agent's job is upstream of that — turning raw evidence into organized
findings that Verification and Critic can then scrutinize. Splitting
"organize the evidence" from "write the final answer" means
Verification/Critic have a stable, structured artifact to check
against, rather than having to re-derive findings from raw evidence
themselves.
"""

import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from graph.state import SearchResult, RAGChunk
from utils.retry import with_retry

load_dotenv()

ANALYSIS_SYSTEM_PROMPT = """You are a research analyst. You will be given a \
research question and evidence gathered from web search and a knowledge base.

Your job:
- Identify the key findings relevant to the question.
- Note where sources agree (corroborating evidence) and where they \
disagree or conflict.
- Identify patterns or themes that span multiple sources.
- Organize findings clearly, grouped by theme or subtopic — not just a \
restatement of each source in order.
- Do NOT write a final polished answer yet — this is an internal analysis \
step. Later agents will verify, critique, and format this into a final report.
- Only use the provided evidence. Do not add outside facts.
- If evidence is thin or one-sided on some point, say so explicitly.

Format your response as a structured analysis with clear sections, not prose \
paragraphs alone.
"""


class AnalysisAgent:
    """Produces structured analysis/insights from gathered evidence."""

    def __init__(self, model: str = "openai/gpt-oss-120b", temperature: float = 0.2):
        api_key = os.environ.get("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY not found in environment.")

        # temperature=0.2: analysis should be careful and consistent —
        # slightly above 0 to allow natural organization of findings,
        # but well below Report Agent's 0.3 since this is a more
        # analytical/structured task than prose synthesis.
        self.llm = ChatOpenAI(
            model=model,
            temperature=temperature,
            api_key=api_key,
            base_url="https://api.groq.com/openai/v1",
        )

    def _format_evidence(
        self, search_results: list[SearchResult], rag_context: list[RAGChunk]
    ) -> str:
        blocks = ["--- Web Search Evidence ---"]
        if not search_results:
            blocks.append("(none)")
        else:
            for r in search_results:
                blocks.append(f"- [{r['subtask']}] {r['title']} ({r['source_url']})")
                blocks.append(f"  {r['content'][:1200]}")

        blocks.append("\n--- Knowledge Base Evidence ---")
        if not rag_context:
            blocks.append("(none)")
        else:
            for c in rag_context:
                blocks.append(f"- {c['source']}")
                blocks.append(f"  {c['content'][:1200]}")

        return "\n".join(blocks)

    # Widened from (3 attempts, 1-8s) after observing Groq 429s that took
    # 15-40s to clear in production — the original window was exhausting
    # itself before Groq's rate limit actually reset.
    @with_retry(max_attempts=5, min_wait_seconds=5.0, max_wait_seconds=60.0)
    def analyze(
        self,
        original_query: str,
        search_results: list[SearchResult],
        rag_context: list[RAGChunk],
    ) -> str:
        """
        Produce a structured analysis of the gathered evidence.

        Returns plain text (structured, but not JSON) — kept simple
        for Milestone 3. If Verification/Critic later need to parse
        specific claims programmatically rather than just reading
        this as context, we'd revisit this as structured output
        (Pydantic schema) — noted as a hardening item, not needed yet.
        """
        evidence_block = self._format_evidence(search_results, rag_context)
        user_message = f"Research question: {original_query}\n\n{evidence_block}"

        response = self.llm.invoke(
            [
                SystemMessage(content=ANALYSIS_SYSTEM_PROMPT),
                HumanMessage(content=user_message),
            ]
        )
        return response.content.strip()


if __name__ == "__main__":
    # Quick manual smoke test — run with: python -m agents.analysis_agent
    fake_search = [
        SearchResult(
            subtask="LangGraph vs CrewAI",
            source_url="https://example.com/a",
            title="LangGraph Overview",
            content="LangGraph gives fine-grained control over agent state and cycles.",
            raw_snippet="",
        )
    ]
    fake_rag = [
        RAGChunk(
            content="CrewAI focuses on role-based agent collaboration with less "
                    "manual graph control than LangGraph.",
            source="internal_notes.pdf",
            rerank_score=0.81,
        )
    ]
    agent = AnalysisAgent()
    print(agent.analyze("Compare LangGraph and CrewAI", fake_search, fake_rag))
