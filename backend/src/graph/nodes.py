"""
Graph Nodes

Thin wrapper functions that adapt each agent's plain Python interface
(e.g. PlannerAgent.plan(query) -> list[str]) into the shape LangGraph
expects: a function that takes the full ResearchState and returns a
dict of state updates to merge in.

Why this indirection matters: agents themselves know nothing about
LangGraph, ResearchState, or the graph at all — they just take typed
inputs and return typed outputs (see planner_agent.py, search_agent.py,
report_agent.py). That's what keeps agents unit-testable in isolation.
This file is the ONLY place that couples agent logic to the graph's
state shape. If ResearchState changes shape later, this is the one
file that needs to adapt — not the agents themselves.

Phase 7 update: every node now catches exceptions from its agent call
instead of letting them propagate uncaught. Production logs showed
persistent Groq 429s eventually exhausting even a widened retry
window — when that happened, the uncaught exception was silently
killing the entire streaming response mid-flight, which is why the
frontend showed "8 agents completed" with an empty final report: the
stream had actually died partway through, not completed successfully.
Each node now logs the failure (tagged with the node name, unlike the
previously indistinguishable raw httpx logs), records it in
state["errors"] (defined in state.py but never actually written to
before this), and returns a clear fallback value so the graph can
still reach END with an honest result instead of dying silently.
"""

from graph.state import ResearchState
from graph.routing import parse_confidence_level
from agents.planner_agent import PlannerAgent
from agents.search_agent import SearchAgent
from agents.rag_agent import RAGAgent
from agents.analysis_agent import AnalysisAgent
from agents.verification_agent import VerificationAgent
from agents.critic_agent import CriticAgent
from agents.citation_agent import CitationAgent
from agents.report_agent import ReportAgent
from utils.logging_config import get_logger

logger = get_logger(__name__)

# Agents are instantiated once at module load, not per-call — avoids
# re-creating LLM clients / tool clients on every graph invocation.
_planner = PlannerAgent()
_search_agent = SearchAgent()
_rag_agent = RAGAgent()
_analysis_agent = AnalysisAgent()
_verification_agent = VerificationAgent()
_critic_agent = CriticAgent()
_citation_agent = CitationAgent()
_report_agent = ReportAgent()


def planner_node(state: ResearchState) -> dict:
    """
    LangGraph node wrapping PlannerAgent.

    Reads: state["original_query"]
    Writes: state["subtasks"], state["current_step"]

    On failure (e.g. Groq exhausted all retries): falls back to
    treating the original query as a single subtask, same fallback
    PlannerAgent itself already uses for a JSON-parsing failure —
    this keeps the graph moving instead of dying on the very first
    node.
    """
    try:
        subtasks = _planner.plan(state["original_query"])
        return {
            "subtasks": subtasks,
            "current_step": "planner_complete",
        }
    except Exception as e:
        logger.error(f"[planner_node] Planning failed: {e}")
        return {
            "subtasks": [state["original_query"]],
            "current_step": "planner_failed",
            "errors": [f"planner_node: {e}"],
        }


def search_node(state: ResearchState) -> dict:
    """
    LangGraph node wrapping SearchAgent.

    Reads: state["subtasks"]
    Writes: state["search_results"] (merged via operator.add reducer
    defined in state.py — safe to later split this into parallel
    per-subtask nodes without changing this contract)

    Note: SearchAgent already fails soft per-subtask internally (see
    search_agent.py) and doesn't call Groq at all, so a full exception
    here would mean something more fundamental broke (e.g. Tavily
    itself down) — still caught so ONE broken external tool can't
    kill the whole pipeline.
    """
    try:
        results = _search_agent.research(state["subtasks"])
        return {
            "search_results": results,
            "current_step": "search_complete",
        }
    except Exception as e:
        logger.error(f"[search_node] Search failed: {e}")
        return {
            "search_results": [],
            "current_step": "search_failed",
            "errors": [f"search_node: {e}"],
        }


def rag_node(state: ResearchState) -> dict:
    """
    LangGraph node wrapping RAGAgent.

    Reads: state["original_query"]
    Writes: state["rag_context"], state["current_step"]

    Note: this retrieves against whatever has already been ingested
    into the persistent knowledge base (via RAGAgent.ingest_file /
    ingest_directory, called separately — not as part of this graph
    run). If nothing has been ingested yet, this returns an empty
    list rather than failing — see RAGAgent.retrieve_context's
    fail-soft behavior. Still wrapped here in case the vector store
    itself is unreachable (e.g. disk/volume issue).
    """
    try:
        context = _rag_agent.retrieve_context(state["original_query"])
        return {
            "rag_context": context,
            "current_step": "rag_complete",
        }
    except Exception as e:
        logger.error(f"[rag_node] Retrieval failed: {e}")
        return {
            "rag_context": [],
            "current_step": "rag_failed",
            "errors": [f"rag_node: {e}"],
        }


def analysis_node(state: ResearchState) -> dict:
    """
    LangGraph node wrapping AnalysisAgent.

    Reads: state["original_query"], state["search_results"], state["rag_context"]
    Writes: state["analysis"], state["current_step"]

    On failure: sets a clear placeholder string (not None) — every
    downstream agent (Verification, Report) treats analysis as text
    to read, so a placeholder string keeps them working with an
    honest "this step failed" signal instead of silently formatting
    the literal word "None" into their prompts.
    """
    try:
        analysis = _analysis_agent.analyze(
            state["original_query"], state["search_results"], state["rag_context"]
        )
        return {
            "analysis": analysis,
            "current_step": "analysis_complete",
        }
    except Exception as e:
        logger.error(f"[analysis_node] Analysis failed: {e}")
        return {
            "analysis": "Analysis could not be generated due to an API error "
                        "(likely a rate limit). Downstream steps will note this.",
            "current_step": "analysis_failed",
            "errors": [f"analysis_node: {e}"],
        }


def verification_node(state: ResearchState) -> dict:
    """
    LangGraph node wrapping VerificationAgent.

    Reads: state["analysis"], state["search_results"], state["rag_context"]
    Writes: state["verification"], state["confidence_level"],
            state["retry_count"], state["current_step"]

    Milestone 4 change: this node now also parses out a structured
    confidence_level from the verification text, and increments
    retry_count whenever confidence is LOW — even before we know
    whether routing will actually send us back to Search (the
    conditional edge, routing.route_after_verification, is what
    decides that). Incrementing here rather than in the routing
    function itself is required because LangGraph conditional edge
    functions can only read state, not write to it.

    On failure: defaults confidence_level to MEDIUM (same safe
    fallback routing.parse_confidence_level already uses for a
    parsing failure) rather than LOW — a failed verification call
    should not trigger a search retry loop or a human-approval block,
    it should just proceed forward with an honest note that
    verification didn't run.
    """
    try:
        verification = _verification_agent.verify(
            state["analysis"], state["search_results"], state["rag_context"]
        )
        confidence_level = parse_confidence_level(verification)

        current_retry_count = state.get("retry_count", 0)
        new_retry_count = (
            current_retry_count + 1 if confidence_level == "LOW" else current_retry_count
        )

        return {
            "verification": verification,
            "confidence_level": confidence_level,
            "retry_count": new_retry_count,
            "current_step": "verification_complete",
        }
    except Exception as e:
        logger.error(f"[verification_node] Verification failed: {e}")
        return {
            "verification": "Verification could not be completed due to an API error "
                            "(likely a rate limit).",
            "confidence_level": "MEDIUM",
            "retry_count": state.get("retry_count", 0),
            "current_step": "verification_failed",
            "errors": [f"verification_node: {e}"],
        }


def critic_node(state: ResearchState) -> dict:
    """
    LangGraph node wrapping CriticAgent.

    Reads: state["original_query"], state["analysis"]
    Writes: state["critique"], state["current_step"]

    Note: deliberately does NOT read state["verification"] — Critic
    judges completeness/quality of the analysis against the original
    question, a different concern from Verification's fact-accuracy
    check. See critic_agent.py docstring for why these stay separate.
    """
    try:
        critique = _critic_agent.critique(state["original_query"], state["analysis"])
        return {
            "critique": critique,
            "current_step": "critic_complete",
        }
    except Exception as e:
        logger.error(f"[critic_node] Critique failed: {e}")
        return {
            "critique": "Critique could not be generated due to an API error "
                        "(likely a rate limit).",
            "current_step": "critic_failed",
            "errors": [f"critic_node: {e}"],
        }


def citation_node(state: ResearchState) -> dict:
    """
    LangGraph node wrapping CitationAgent.

    Reads: state["original_query"], state["search_results"], state["rag_context"]
    Writes: state["citations"], state["current_step"]
    """
    try:
        citations = _citation_agent.generate_citations(
            state["original_query"], state["search_results"], state["rag_context"]
        )
        return {
            "citations": citations,
            "current_step": "citation_complete",
        }
    except Exception as e:
        logger.error(f"[citation_node] Citation generation failed: {e}")
        return {
            "citations": "## References\n\n(Citations could not be generated due to "
                         "an API error.)",
            "current_step": "citation_failed",
            "errors": [f"citation_node: {e}"],
        }


def report_node(state: ResearchState) -> dict:
    """
    LangGraph node wrapping ReportAgent.

    Reads: state["original_query"], state["analysis"], state["verification"],
           state["critique"], state["citations"]
    Writes: state["final_report"], state["current_step"]

    This is the most important node to fail soft in the whole graph —
    it's the last content-producing step, and an uncaught exception
    here previously meant the entire streaming response died with
    nothing to show the user at all. Now it always returns a real,
    honest string for final_report, even on failure.
    """
    try:
        report = _report_agent.generate_report(
            original_query=state["original_query"],
            analysis=state["analysis"],
            verification=state["verification"],
            critique=state["critique"],
            citations=state["citations"],
        )
        return {
            "final_report": report,
            "current_step": "report_complete",
        }
    except Exception as e:
        logger.error(f"[report_node] Report generation failed: {e}")
        return {
            "final_report": (
                "**Report generation failed.**\n\n"
                "This was most likely caused by the LLM provider rate-limiting "
                "requests. Please wait a minute and try the same query again.\n\n"
                "Partial results are still available below where they succeeded.\n\n"
                f"--- Analysis ---\n{state.get('analysis') or '(not available)'}\n\n"
                f"--- Citations ---\n{state.get('citations') or '(not available)'}"
            ),
            "current_step": "report_failed",
            "errors": [f"report_node: {e}"],
        }


def human_approval_node(state: ResearchState) -> dict:
    """
    Human-in-the-loop approval gate (Milestone 4).

    Phase 7 fix: the original implementation called Python's blocking
    input() to prompt for approval in a terminal. That is fundamentally
    incompatible with running behind a FastAPI streaming endpoint in
    Docker — there is no interactive terminal attached to read from,
    so any LOW-confidence run would hang the request indefinitely (or
    raise EOFError immediately, depending on how stdin is configured).

    Until real human-in-the-loop is implemented properly (LangGraph's
    checkpointing + interrupt(), which pauses execution and resumes
    later via a UI action — explicit future scope, not a quick fix),
    this auto-approves every result. This does not change behavior for
    the common case (confidence was already auto-approved unless LOW)
    — it only removes the blocking call for the LOW-confidence case,
    replacing a hang/crash with a report that is still clearly marked
    as low-confidence for the user to judge themselves.
    """
    if state.get("confidence_level") != "LOW":
        return {"human_approved": True, "current_step": "human_approval_auto"}

    logger.warning(
        "[human_approval_node] Confidence is LOW after retries — "
        "auto-approving with no blocking prompt (see docstring: interactive "
        "input() is not viable behind an API). Report is still labeled "
        "low-confidence for the user to see."
    )

    return {
        "human_approved": True,
        "current_step": "human_approval_auto_low_confidence",
    }