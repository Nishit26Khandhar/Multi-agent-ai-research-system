"""
Planner Agent

Role: Understand user intent, break complex research queries into
1-3 focused subtasks that the Search Agent can act on independently.

Why this agent exists as a separate step (not just "search whatever
the user typed"): a raw user query like "compare LangGraph and
CrewAI for production multi-agent systems" is really 2-3 distinct
research questions bundled together. Decomposing upfront means the
Search Agent runs focused queries instead of one vague one, which
directly improves retrieval quality downstream — this is the single
highest-leverage step in the whole pipeline for answer quality.

This agent is deliberately "dumb" in scope: it does NOT search,
scrape, or retrieve anything itself. Single responsibility — it only
reasons about *what* to research, not *how*.
"""

import os
import json
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from utils.retry import with_retry
from utils.logging_config import get_logger

load_dotenv()
logger = get_logger(__name__)

PLANNER_SYSTEM_PROMPT = """You are a research planning assistant. \
Given a user's research query, break it down into 1-3 focused, \
independent subtasks that together fully answer the original query.

Rules:
- Each subtask should be a specific, searchable question or topic.
- Do not create more subtasks than necessary — simple queries may need only 1.
- Subtasks should be independent enough to research in parallel.
- Respond ONLY with a JSON array of strings. No preamble, no markdown, no explanation.

Example:
User query: "Compare LangGraph and CrewAI for production multi-agent systems"
Response: ["LangGraph architecture and production readiness for multi-agent systems", \
"CrewAI architecture and production readiness for multi-agent systems", \
"Key differences between LangGraph and CrewAI for enterprise use cases"]
"""


class PlannerAgent:
    """Decomposes a user query into a list of research subtasks."""

    def __init__(self, model: str = "openai/gpt-oss-120b", temperature: float = 0.0):
        api_key = os.environ.get("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY not found in environment.")

        # temperature=0.0: planning/decomposition should be deterministic
        # and consistent, not creative — we want reliable structured
        # output, not variety.
        self.llm = ChatOpenAI(
            model=model,
            temperature=temperature,
            api_key=api_key,
            base_url="https://api.groq.com/openai/v1",
        )

    # Widened from (3 attempts, 1-8s) — see analysis_agent.py for why.
    @with_retry(max_attempts=5, min_wait_seconds=5.0, max_wait_seconds=60.0)
    def plan(self, query: str) -> list[str]:
        """
        Break a user query into research subtasks.

        Returns a list of subtask strings. Falls back to a single
        subtask (the original query, unmodified) if the LLM output
        can't be parsed — this keeps the graph moving instead of
        halting the whole run over a JSON formatting hiccup. Stricter
        structured-output enforcement (e.g. function calling /
        Pydantic-validated output) is a Phase 5/6 hardening item.
        """
        response = self.llm.invoke(
            [
                SystemMessage(content=PLANNER_SYSTEM_PROMPT),
                HumanMessage(content=query),
            ]
        )

        raw = response.content.strip()
        # Defensive cleanup in case the model wraps output in markdown
        # fences despite being told not to.
        if raw.startswith("```"):
            raw = raw.strip("`")
            if raw.startswith("json"):
                raw = raw[4:].strip()

        try:
            subtasks = json.loads(raw)
            if not isinstance(subtasks, list) or not all(isinstance(s, str) for s in subtasks):
                raise ValueError("Parsed output is not a list of strings")
            if not subtasks:
                raise ValueError("Planner returned an empty subtask list")
            return subtasks
        except (json.JSONDecodeError, ValueError):
            # Fallback: treat the whole original query as a single subtask.
            return [query]


if __name__ == "__main__":
    # Quick manual smoke test — run with: python -m agents.planner_agent
    agent = PlannerAgent()
    subtasks = agent.plan(
        "Compare LangGraph and CrewAI for production multi-agent systems"
    )
    for i, task in enumerate(subtasks, 1):
        print(f"{i}. {task}")
