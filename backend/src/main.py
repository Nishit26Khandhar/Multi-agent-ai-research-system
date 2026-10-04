"""
Main entry point — Phase 6.1 (Evaluation metrics added).

Every run now automatically collects structural metrics (latency per
node, tool/agent success rate, end-to-end success) via
evaluation.metrics.MetricsCollector and citation accuracy via
evaluation.citation_checker — both free, local, no extra API calls.

RAGAS quality metrics (faithfulness, relevancy, precision/recall) are
NOT run automatically here — they cost real LLM-judge API calls per
run, so triggering them is opt-in via --evaluate, not automatic.

Usage:
    python src/main.py "What is LangGraph?"                # normal run + free metrics
    python src/main.py "What is LangGraph?" --evaluate      # also runs RAGAS (costs extra calls)
    python src/main.py --session                            # interactive multi-turn
"""

import sys
import json
from config.settings import load_settings
from graph.workflow import build_workflow
from graph.state import ResearchState
from memory.session_manager import SessionManager
from evaluation.metrics import MetricsCollector
from evaluation.citation_checker import check_citation_accuracy
from utils.logging_config import configure_logging, new_run_id, get_logger

logger = get_logger(__name__)


def build_initial_state(query: str) -> ResearchState:
    return {
        "original_query": query,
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


def run_query(query: str, collector: MetricsCollector, run_id: str):
    """
    Runs a query through the graph WITH metrics collection wrapped
    around it. Returns (final_state, run_metrics).
    """
    app = build_workflow()
    initial_state = build_initial_state(query)
    return collector.run_with_metrics(app, initial_state, run_id)


def print_result(final_state: dict, run_metrics, run_evaluate: bool) -> None:
    print("=" * 60)
    print("SUBTASKS IDENTIFIED")
    print("=" * 60)
    for i, task in enumerate(final_state.get("subtasks", []), 1):
        print(f"{i}. {task}")

    print("\n" + "=" * 60)
    print("FINAL REPORT")
    print("=" * 60)
    print(final_state.get("final_report"))

    print("\n" + "=" * 60)
    print("HUMAN APPROVAL")
    print("=" * 60)
    print("Approved" if final_state.get("human_approved") else "NOT approved")

    # --- Phase 6.1: structural metrics (always run, free) ---
    print("\n" + "=" * 60)
    print("EVALUATION — STRUCTURAL METRICS (free, no LLM judge)")
    print("=" * 60)
    print(json.dumps(run_metrics.summary(), indent=2))

    # --- Phase 6.3: citation accuracy (always run, free) ---
    citations = final_state.get("citations")
    if citations:
        print("\n" + "=" * 60)
        print("EVALUATION — CITATION ACCURACY (free, rule-based)")
        print("=" * 60)
        citation_result = check_citation_accuracy(
            citations, final_state.get("search_results", []), final_state.get("rag_context", [])
        )
        print(json.dumps(citation_result, indent=2))

    # --- Phase 6.2: RAGAS (opt-in, costs real LLM-judge calls) ---
    if run_evaluate and final_state.get("final_report"):
        print("\n" + "=" * 60)
        print("EVALUATION — RAGAS QUALITY METRICS (uses LLM judge, costs credits)")
        print("=" * 60)
        try:
            from evaluation.ragas_eval import RagasEvaluator, build_contexts_from_state

            evaluator = RagasEvaluator()
            contexts = build_contexts_from_state(
                final_state.get("search_results", []), final_state.get("rag_context", [])
            )
            scores = evaluator.evaluate_run(
                question=final_state["original_query"],
                answer=final_state["final_report"],
                contexts=contexts,
            )
            print(json.dumps(scores, indent=2))
        except Exception as e:
            logger.error(f"RAGAS evaluation failed: {e}")
            print(f"(RAGAS evaluation failed — likely needs OpenAI credits: {e})")


def run_interactive_session(run_evaluate: bool):
    session_manager = SessionManager()
    collector = MetricsCollector()
    session_id = session_manager.create_session()
    print(f"Started session: {session_id}")
    print("Type your research questions. Type 'exit' to end the session.\n")

    while True:
        query = input("You: ").strip()
        if query.lower() in ("exit", "quit"):
            break
        if not query:
            continue

        run_id = new_run_id()
        final_state, run_metrics = run_query(query, collector, run_id)
        print_result(final_state, run_metrics, run_evaluate)

        if final_state.get("final_report"):
            session_manager.add_exchange(session_id, query, final_state["final_report"])

    print("\n" + "=" * 60)
    print("SESSION AGGREGATE METRICS")
    print("=" * 60)
    print(json.dumps(collector.aggregate_summary(), indent=2))


def main():
    configure_logging()
    load_settings()

    run_evaluate = "--evaluate" in sys.argv
    session_mode = "--session" in sys.argv

    if session_mode:
        run_interactive_session(run_evaluate)
        return

    args = [a for a in sys.argv[1:] if a not in ("--evaluate", "--session")]
    query = " ".join(args) if args else input("Enter your research question: ").strip()

    if not query:
        print("No query provided. Exiting.")
        return

    run_id = new_run_id()
    print(f"\nResearching: {query}\n")
    logger.info(f"Query: {query}")

    collector = MetricsCollector()
    final_state, run_metrics = run_query(query, collector, run_id)
    print_result(final_state, run_metrics, run_evaluate)


if __name__ == "__main__":
    main()
