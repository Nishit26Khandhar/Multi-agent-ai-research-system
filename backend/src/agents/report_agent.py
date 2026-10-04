"""
Report Agent

Role: Produce the final report, apply formatting, add confidence scores.

Milestone 3 update: Report Agent's job has shifted. In Milestones 1-2
it synthesized directly from raw evidence. Now that Analysis,
Verification, Critic, and Citation agents sit upstream of it, Report
Agent's job is to ASSEMBLE their outputs into one polished, final
document — not to re-derive findings from raw evidence itself.

Why this handoff matters: by the time Report Agent runs, the content
has already been organized (Analysis), fact-checked (Verification),
reviewed for completeness (Critic), and referenced (Citation). Report
Agent's remaining job is presentation — writing this into a clear,
well-formatted final answer for the user, incorporating the
verification confidence level and any critic notes that are still
relevant, rather than hiding that work from the user.
"""

import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from utils.retry import with_retry

load_dotenv()

REPORT_SYSTEM_PROMPT = """You are a research report writer. You will be given \
the original research question, along with four inputs already produced by \
upstream specialists:

1. Analysis — organized findings from the gathered evidence
2. Verification — a fact-check of the analysis, with a confidence level
3. Critique — notes on completeness/gaps in the analysis
4. Citations — a formatted reference list

Your job:
- Write a clear, polished, final answer to the original question based on \
the Analysis.
- If Verification flagged any unsupported claims, do NOT include those \
claims in the final report as stated — either soften them appropriately or \
omit them.
- If Critique identified missing angles that the evidence actually could \
support, note them; if evidence was genuinely insufficient for that angle, \
say so honestly rather than filling the gap yourself.
- Include the overall confidence level from Verification near the start of \
the report.
- Include the Citations section at the end, unmodified.
- Write in clear prose with headers for readability if the topic has \
multiple sub-parts.
- Do not add facts beyond what Analysis/Verification/Citations support.
"""


class ReportAgent:
    """Assembles Analysis + Verification + Critique + Citations into the final report."""

    def __init__(self, model: str = "openai/gpt-oss-120b", temperature: float = 0.3):
        api_key = os.environ.get("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY not found in environment.")

        # temperature=0.3: presentation/prose task, same reasoning as
        # Milestones 1-2 — enough room for natural writing, low enough
        # to stay grounded in the upstream agents' work.
        self.llm = ChatOpenAI(
            model=model,
            temperature=temperature,
            api_key=api_key,
            base_url="https://api.groq.com/openai/v1",
        )

    # Widened from (3 attempts, 1-8s). Report Agent runs LAST in the
    # pipeline, after Planner/Analysis/Verification/Critic/Citation have
    # already spent Groq's rate-limit budget — it needs the most patience
    # of any agent, not the least. Observed 429s clearing in 15-40s in
    # production, so this gives real headroom rather than papering over it.
    @with_retry(max_attempts=6, min_wait_seconds=8.0, max_wait_seconds=90.0)
    def generate_report(
        self,
        original_query: str,
        analysis: str,
        verification: str,
        critique: str,
        citations: str,
    ) -> str:
        """
        Assemble the final report from upstream agent outputs.

        Returns a plain string. Unlike Milestones 1-2, this no longer
        touches raw search_results/rag_context at all — by design,
        Report Agent trusts the pipeline that already processed that
        evidence, rather than re-reading it from scratch.
        """
        user_message = (
            f"Original question: {original_query}\n\n"
            f"--- Analysis ---\n{analysis}\n\n"
            f"--- Verification ---\n{verification}\n\n"
            f"--- Critique ---\n{critique}\n\n"
            f"--- Citations ---\n{citations}"
        )

        response = self.llm.invoke(
            [
                SystemMessage(content=REPORT_SYSTEM_PROMPT),
                HumanMessage(content=user_message),
            ]
        )
        return response.content.strip()


if __name__ == "__main__":
    # Quick manual smoke test — run with: python -m agents.report_agent
    agent = ReportAgent()
    report = agent.generate_report(
        original_query="What is LangGraph?",
        analysis="LangGraph is a library for building stateful, multi-actor "
                 "applications with LLMs, extending LangChain with cyclic graph support.",
        verification="## Verification Findings\nNo significant issues found.\n\n"
                      "## Confidence Level\nHIGH — claim is directly supported by source.",
        critique="## Coverage Check\nAddresses the question adequately.\n\n"
                  "## Suggested Improvements\nNone — analysis is thorough.",
        citations="## References\n\n[W1] LangGraph Docs — https://langchain-ai.github.io/langgraph/\n"
                   "     Official documentation describing LangGraph's core purpose.",
    )
    print(report)
