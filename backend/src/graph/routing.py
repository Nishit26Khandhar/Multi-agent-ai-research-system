"""
Routing utilities — logic used by the graph's conditional edges.

Kept separate from nodes.py because this is decision logic (pure
functions: state -> route name), not agent-wrapping logic. Conditional
edge functions in LangGraph must be plain functions that read state
and return a string — they can't call agents or do I/O themselves.
"""

import re
from graph.state import ResearchState

MAX_VERIFICATION_RETRIES = 2


def parse_confidence_level(verification_text: str) -> str:
    """
    Extract HIGH / MEDIUM / LOW from VerificationAgent's output text.

    VerificationAgent is instructed (see verification_agent.py's
    system prompt) to always end with a line like:
        "HIGH — claim is directly supported by source."

    This is a pragmatic text-parsing approach for Milestone 4, not a
    robust one — if the LLM ever deviates from the requested format,
    this falls back to MEDIUM (a safe middle ground: won't trigger
    an infinite retry loop via LOW, but also won't skip scrutiny by
    assuming HIGH). Replacing this with structured output (e.g. the
    LLM call returning a Pydantic-validated object with a
    confidence: Literal["HIGH","MEDIUM","LOW"] field) is a natural
    Phase 6 hardening step once you're measuring how often parsing
    actually fails in practice.
    """
    match = re.search(r"\b(HIGH|MEDIUM|LOW)\b", verification_text.upper())
    if match:
        return match.group(1)
    return "MEDIUM"  # safe fallback — see docstring


def route_after_verification(state: ResearchState) -> str:
    """
    Conditional edge: decide whether to loop back to Search or
    proceed to Critic, based on Verification's confidence level.

    Returns "search" or "critic" — these strings map to actual node
    names in the conditional edge mapping defined in workflow.py.
    """
    confidence = state.get("confidence_level", "MEDIUM")
    retry_count = state.get("retry_count", 0)

    if confidence == "LOW" and retry_count < MAX_VERIFICATION_RETRIES:
        return "search"

    return "critic"
