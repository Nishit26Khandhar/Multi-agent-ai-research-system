"""
Verification Agent

Role: Fact check, verify claims, cross-check sources.

Takes the Analysis Agent's output and checks it against the original
evidence — flagging claims that aren't actually supported by the
sources, or that only one source supports where the analysis implied
broader agreement. Produces a confidence assessment, not just a
pass/fail.

Why this is a separate agent from Analysis (not just "ask Analysis to
double check itself"): asking the same LLM call/context to both
generate claims AND verify them is a weak self-check — a model is
more likely to defend its own prior output than critically re-examine
it from scratch. Giving Verification a clean look at the ORIGINAL
evidence (not just the analysis text) and asking "is this actually
supported" is a meaningfully different task, which is why this is its
own agent with its own prompt and reasoning.
"""

import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from graph.state import SearchResult, RAGChunk
from utils.retry import with_retry

load_dotenv()

VERIFICATION_SYSTEM_PROMPT = """You are a fact-checking verifier. You will be \
given an analysis document and the original evidence it was based on.

Your job:
- Check each significant claim in the analysis against the original evidence.
- Flag any claim that is NOT actually supported by the provided evidence \
(the analyst may have overstated, generalized, or misread something).
- Flag any claim supported by only a single weak source where the analysis \
implies broader consensus.
- Note if the evidence itself is contradictory on any point the analysis \
treats as settled.
- Do not fact-check against your own general knowledge — only check whether \
the analysis is faithful to the evidence it was given.
- Conclude with an overall confidence level: HIGH, MEDIUM, or LOW, and a \
one-sentence justification.

Format:
## Verification Findings
- (list specific issues found, or "No significant issues found" if the \
analysis is well-supported)

## Confidence Level
HIGH | MEDIUM | LOW — [justification]
"""


class VerificationAgent:
    """Fact-checks Analysis Agent output against the original evidence."""

    def __init__(self, model: str = "openai/gpt-oss-120b", temperature: float = 0.0):
        api_key = os.environ.get("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY not found in environment.")

        # temperature=0.0: verification is a checking task, not a
        # creative one — we want the most consistent, literal
        # judgment possible, same reasoning as PlannerAgent.
        self.llm = ChatOpenAI(
            model=model,
            temperature=temperature,
            api_key=api_key,
            base_url="https://api.groq.com/openai/v1",
        )

    def _format_evidence(
        self, search_results: list[SearchResult], rag_context: list[RAGChunk]
    ) -> str:
        blocks = ["--- Original Web Search Evidence ---"]
        if not search_results:
            blocks.append("(none)")
        else:
            for r in search_results:
                blocks.append(f"- {r['title']} ({r['source_url']})")
                blocks.append(f"  {r['content'][:1200]}")

        blocks.append("\n--- Original Knowledge Base Evidence ---")
        if not rag_context:
            blocks.append("(none)")
        else:
            for c in rag_context:
                blocks.append(f"- {c['source']}")
                blocks.append(f"  {c['content'][:1200]}")

        return "\n".join(blocks)

    # Widened from (3 attempts, 1-8s) — see analysis_agent.py for why.
    @with_retry(max_attempts=5, min_wait_seconds=5.0, max_wait_seconds=60.0)
    def verify(
        self,
        analysis: str,
        search_results: list[SearchResult],
        rag_context: list[RAGChunk],
    ) -> str:
        """
        Verify the analysis against the original evidence.

        Returns plain text containing verification findings + a
        confidence level (HIGH/MEDIUM/LOW). Parsing the confidence
        level out programmatically (e.g. for conditional routing —
        "if LOW, trigger human approval") is Milestone 4 scope, where
        we'll likely switch this to structured output.
        """
        evidence_block = self._format_evidence(search_results, rag_context)
        user_message = f"--- Analysis to Verify ---\n{analysis}\n\n{evidence_block}"

        response = self.llm.invoke(
            [
                SystemMessage(content=VERIFICATION_SYSTEM_PROMPT),
                HumanMessage(content=user_message),
            ]
        )
        return response.content.strip()


if __name__ == "__main__":
    # Quick manual smoke test — run with: python -m agents.verification_agent
    fake_analysis = (
        "LangGraph and CrewAI are both widely regarded as the industry-standard "
        "frameworks for multi-agent systems, with near-identical adoption rates."
    )
    fake_search = [
        SearchResult(
            subtask="LangGraph vs CrewAI",
            source_url="https://example.com/a",
            title="LangGraph Overview",
            content="LangGraph gives fine-grained control over agent state and cycles.",
            raw_snippet="",
        )
    ]
    agent = VerificationAgent()
    print(agent.verify(fake_analysis, fake_search, []))
