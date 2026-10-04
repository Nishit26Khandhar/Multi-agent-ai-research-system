"""
Workflow — the actual LangGraph StateGraph definition.

Milestone 1 flow (linear, no branching yet):

    START -> planner -> search -> report -> END

This is intentionally the simplest possible graph shape. Later
milestones add:
  - RAG node (parallel to or after search)
  - Analysis / Verification / Critic / Citation nodes
  - Conditional edges (e.g. low-confidence report -> human approval,
    Verification failure -> loop back to search)

Building the linear happy-path first lets us validate that state
flows correctly through every node before we add branching logic on
top of it — branching bugs are much harder to debug in a graph that
hasn't already been proven to work linearly.
"""

from langgraph.graph import StateGraph, START, END
from graph.state import ResearchState
from graph.routing import route_after_verification
from graph.nodes import (
    planner_node,
    search_node,
    rag_node,
    analysis_node,
    verification_node,
    critic_node,
    citation_node,
    report_node,
    human_approval_node,
)


def build_workflow():
    """
    Constructs and compiles the Milestone 4 research graph.

    Flow:
        START -> planner -> search -> rag -> analysis -> verification
              -> [conditional: LOW confidence + retries left -> back to search
                              | otherwise -> critic]
              -> critic -> citation -> report -> human_approval -> END

    This is the first milestone with real branching: verification can
    loop back to search up to MAX_VERIFICATION_RETRIES times (see
    graph/routing.py) before being forced forward regardless of
    confidence — an unconditional retry loop would risk running
    forever on a genuinely under-evidenced query, so the cap exists
    to guarantee termination.
    """
    graph = StateGraph(ResearchState)

    graph.add_node("planner", planner_node)
    graph.add_node("search", search_node)
    graph.add_node("rag", rag_node)
    graph.add_node("analysis", analysis_node)
    graph.add_node("verification", verification_node)
    graph.add_node("critic", critic_node)
    graph.add_node("citation", citation_node)
    graph.add_node("report", report_node)
    graph.add_node("human_approval", human_approval_node)

    graph.add_edge(START, "planner")
    graph.add_edge("planner", "search")
    graph.add_edge("search", "rag")
    graph.add_edge("rag", "analysis")
    graph.add_edge("analysis", "verification")

    # Conditional edge: verification's outcome determines whether we
    # loop back to search or proceed forward. The dict maps the
    # string returned by route_after_verification() to actual node
    # names — they happen to match here, but LangGraph requires this
    # explicit mapping regardless.
    graph.add_conditional_edges(
        "verification",
        route_after_verification,
        {"search": "search", "critic": "critic"},
    )

    graph.add_edge("critic", "citation")
    graph.add_edge("citation", "report")
    graph.add_edge("report", "human_approval")
    graph.add_edge("human_approval", END)

    return graph.compile()


if __name__ == "__main__":
    # Quick manual smoke test — run with: python -m graph.workflow
    app = build_workflow()

    initial_state: ResearchState = {
        "original_query": "What is LangGraph and how does it differ from LangChain?",
        "subtasks": [],
        "search_results": [],
        "rag_context": [],
        "analysis": None,
        "verification": None,
        "confidence_level": None,
        "retry_count": 0,
        "critique": None,
        "citations": None,
        "final_report": None,
        "human_approved": None,
        "current_step": "start",
        "errors": [],
    }

    final_state = app.invoke(initial_state)
    print("=== SUBTASKS ===")
    for t in final_state["subtasks"]:
        print(f"- {t}")

    print("\n=== FINAL REPORT ===")
    print(final_state["final_report"])
