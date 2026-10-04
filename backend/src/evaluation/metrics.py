"""
Metrics Collector — Phase 6.1: structural evaluation metrics.

Role: measure things about the SYSTEM's behavior (latency, whether
each tool/agent succeeded or failed, end-to-end completion) as
opposed to things about ANSWER QUALITY (faithfulness, relevance,
hallucination rate — which need an LLM-as-judge and are Phase 6.2's
RAGAS integration).

Why this split matters: structural metrics (did the search tool
succeed, how long did each node take) are measurable from ANY run,
including ones happening right now with your OpenAI credits still
pending — timing and success/failure don't require an LLM call to
evaluate. Quality metrics genuinely require another LLM to judge the
output, so they're blocked the same way the pipeline itself is. This
lets you start collecting real operational data immediately, and
layer quality metrics on top once credits are available.

Design: this wraps around a graph run rather than being baked into
every node's code — keeping evaluation as a cross-cutting concern
observing execution, not scattered timing code inside each agent.
"""

import time
from dataclasses import dataclass, field
from typing import Optional
from utils.logging_config import get_logger

logger = get_logger(__name__)


@dataclass
class NodeMetric:
    node_name: str
    duration_seconds: float
    success: bool
    error: Optional[str] = None


@dataclass
class RunMetrics:
    """All metrics collected for a single graph run (one query)."""

    query: str
    run_id: str
    node_metrics: list[NodeMetric] = field(default_factory=list)
    total_duration_seconds: Optional[float] = None
    end_to_end_success: bool = False
    retry_count: int = 0
    confidence_level: Optional[str] = None

    @property
    def tool_agent_success_rate(self) -> float:
        """
        Fraction of nodes that completed without error. This is the
        "Agent success rate" / "Tool success rate" metric from your
        roadmap — measured at the node level since in this
        architecture, each node IS one agent's (or tool's) execution.
        """
        if not self.node_metrics:
            return 0.0
        successes = sum(1 for m in self.node_metrics if m.success)
        return successes / len(self.node_metrics)

    def summary(self) -> dict:
        return {
            "run_id": self.run_id,
            "query": self.query,
            "total_duration_seconds": round(self.total_duration_seconds or 0, 2),
            "end_to_end_success": self.end_to_end_success,
            "tool_agent_success_rate": round(self.tool_agent_success_rate, 2),
            "retry_count": self.retry_count,
            "confidence_level": self.confidence_level,
            "node_breakdown": [
                {
                    "node": m.node_name,
                    "duration_seconds": round(m.duration_seconds, 2),
                    "success": m.success,
                    "error": m.error,
                }
                for m in self.node_metrics
            ],
        }


class MetricsCollector:
    """
    Wraps a compiled LangGraph app's execution, timing each node and
    recording success/failure, without needing to modify any
    node/agent code.
    """

    def __init__(self):
        self.runs: list[RunMetrics] = []

    def run_with_metrics(self, app, initial_state: dict, run_id: str) -> tuple[dict, RunMetrics]:
        """
        Execute a compiled graph via `.stream()` (not `.invoke()`) so
        we can observe and time each node's completion individually,
        then return both the final state AND a RunMetrics object.

        Using .stream() here — the same LangGraph method the
        streaming API endpoint uses — is a nice architectural
        consistency: evaluation observes execution the same way a
        real-time client would, rather than needing a separate
        code path.
        """
        metrics = RunMetrics(query=initial_state["original_query"], run_id=run_id)
        run_start = time.time()
        final_state = dict(initial_state)

        try:
            for step_output in app.stream(initial_state):
                for node_name, updates in step_output.items():
                    # LangGraph's .stream() doesn't give us per-node
                    # timing directly, so we time the gap between
                    # yields — a reasonable approximation of that
                    # node's duration for a linear-ish graph. Not
                    # perfectly precise under heavy parallelism, but
                    # accurate enough for the operational visibility
                    # this metric is meant to provide.
                    node_start = getattr(self, "_last_yield_time", run_start)
                    node_end = time.time()
                    duration = node_end - node_start
                    self._last_yield_time = node_end

                    has_error = bool(updates.get("errors"))
                    metrics.node_metrics.append(
                        NodeMetric(
                            node_name=node_name,
                            duration_seconds=duration,
                            success=not has_error,
                            error=str(updates.get("errors")) if has_error else None,
                        )
                    )
                    final_state.update(updates)
                    logger.info(f"[metrics] node='{node_name}' duration={duration:.2f}s")

            metrics.end_to_end_success = final_state.get("final_report") is not None
            metrics.retry_count = final_state.get("retry_count", 0)
            metrics.confidence_level = final_state.get("confidence_level")

        except Exception as e:
            logger.error(f"Run failed: {e}")
            metrics.end_to_end_success = False
            metrics.node_metrics.append(
                NodeMetric(node_name="UNKNOWN", duration_seconds=0, success=False, error=str(e))
            )

        metrics.total_duration_seconds = time.time() - run_start
        self.runs.append(metrics)
        return final_state, metrics

    def aggregate_summary(self) -> dict:
        """
        Cross-run aggregate stats — useful once you've run several
        queries and want overall system health, not just one run's
        numbers.
        """
        if not self.runs:
            return {"message": "No runs recorded yet."}

        avg_duration = sum(r.total_duration_seconds or 0 for r in self.runs) / len(self.runs)
        success_rate = sum(1 for r in self.runs if r.end_to_end_success) / len(self.runs)
        avg_tool_success = sum(r.tool_agent_success_rate for r in self.runs) / len(self.runs)

        return {
            "total_runs": len(self.runs),
            "end_to_end_success_rate": round(success_rate, 2),
            "average_duration_seconds": round(avg_duration, 2),
            "average_tool_agent_success_rate": round(avg_tool_success, 2),
        }


if __name__ == "__main__":
    # Quick manual smoke test — run with: python -m evaluation.metrics
    # Uses a FAKE graph app (no LangGraph, no API keys) to prove the
    # metrics collection logic itself is correct in isolation.
    class FakeApp:
        """Simulates a compiled LangGraph app's .stream() interface."""

        def stream(self, initial_state):
            yield {"planner": {"current_step": "planner_complete"}}
            time.sleep(0.05)
            yield {"search": {"current_step": "search_complete"}}
            time.sleep(0.05)
            yield {
                "report": {
                    "current_step": "report_complete",
                    "final_report": "This is a fake report.",
                    "retry_count": 0,
                    "confidence_level": "HIGH",
                }
            }

    collector = MetricsCollector()
    final_state, metrics = collector.run_with_metrics(
        FakeApp(), {"original_query": "test query"}, run_id="test-run-1"
    )

    import json
    print(json.dumps(metrics.summary(), indent=2))

    assert metrics.end_to_end_success is True
    assert metrics.tool_agent_success_rate == 1.0
    assert len(metrics.node_metrics) == 3
    print("\nAll metrics assertions passed.")

    print("\nAggregate summary:")
    print(json.dumps(collector.aggregate_summary(), indent=2))
