"""
Critic Agent

Role: Review the generated answer, detect missing information, suggest
improvements.

This is deliberately a DIFFERENT job from Verification. Verification
asks "is this factually accurate given the evidence?" — Critic asks
"is this actually a good, complete answer to what was asked?" You can
pass verification (every claim is well-supported) while still failing
critique (the analysis ignored half the original question, or missed
an obvious angle). Keeping these as two separate agents means each
has a focused, single-responsibility prompt rather than one agent
trying to juggle both fact-accuracy and answer-quality at once.
"""

import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from utils.retry import with_retry

load_dotenv()

CRITIC_SYSTEM_PROMPT = """You are a critical reviewer for research analyses. \
You will be given the original research question and an analysis produced \
in response to it.

Your job:
- Check whether the analysis actually addresses every part of the original \
question — flag anything the question asked for that the analysis skipped.
- Identify missing angles or perspectives a thorough analysis should cover.
- Note if the analysis is vague, generic, or could be more specific.
- Note if the structure/organization could be clearer.
- Be constructive: every issue you raise should come with a specific \
suggestion for how to fix it.
- If the analysis is genuinely strong and complete, say so plainly — don't \
invent issues for the sake of having feedback.

Format:
## Coverage Check
- Does the analysis address the full original question? (yes/no + specifics)

## Suggested Improvements
- (specific, actionable suggestions, or "None — analysis is thorough")
"""


class CriticAgent:
    """Reviews analysis for completeness and quality (not factual accuracy)."""

    def __init__(self, model: str = "openai/gpt-oss-120b", temperature: float = 0.2):
        api_key = os.environ.get("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY not found in environment.")

        # temperature=0.2: similar reasoning to Analysis Agent — needs
        # some judgment/nuance to spot gaps, but should stay consistent
        # rather than creatively inventing critiques.
        self.llm = ChatOpenAI(
            model=model,
            temperature=temperature,
            api_key=api_key,
            base_url="https://api.groq.com/openai/v1",
        )

    # Widened from (3 attempts, 1-8s) — see analysis_agent.py for why.
    @with_retry(max_attempts=5, min_wait_seconds=5.0, max_wait_seconds=60.0)
    def critique(self, original_query: str, analysis: str) -> str:
        """
        Review the analysis for completeness/quality against the
        original question.

        Note: this deliberately does NOT receive the raw evidence —
        Critic isn't fact-checking (that's Verification's job), it's
        judging whether the analysis is a complete, well-structured
        answer to what was asked. Keeping evidence out of this call
        keeps the two agents' responsibilities cleanly separated.
        """
        user_message = (
            f"Original question: {original_query}\n\n"
            f"--- Analysis to Review ---\n{analysis}"
        )

        response = self.llm.invoke(
            [
                SystemMessage(content=CRITIC_SYSTEM_PROMPT),
                HumanMessage(content=user_message),
            ]
        )
        return response.content.strip()


if __name__ == "__main__":
    # Quick manual smoke test — run with: python -m agents.critic_agent
    fake_query = "Compare LangGraph and CrewAI for production use, including cost and community support"
    fake_analysis = (
        "LangGraph offers fine-grained control over agent state via graphs. "
        "CrewAI focuses on role-based agent collaboration."
    )
    agent = CriticAgent()
    print(agent.critique(fake_query, fake_analysis))
