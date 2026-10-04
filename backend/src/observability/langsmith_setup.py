"""
LangSmith tracing — call enable_tracing() once, at import time in
api/main.py, before the graph is built.

Does NOT require touching graph/workflow.py, graph/nodes.py, or any
agent. LangChain and LangGraph read the LANGCHAIN_TRACING_V2 env var
automatically and trace every chain/agent/tool call that runs
afterward — full visibility into agent handoffs (planner -> search ->
rag -> analysis -> verification -> critic -> citation -> report),
tool calls, token usage, and per-node latency in the LangSmith UI,
with zero instrumentation inside your graph.

Requires:
    pip install langsmith
    LANGSMITH_API_KEY set in .env (get a free key at smith.langchain.com)
"""

import os
from utils.logging_config import get_logger

logger = get_logger(__name__)


def enable_tracing(project_name: str = "multi-agent-research-system") -> bool:
    """
    Turns on LangSmith tracing for every LangChain/LangGraph call made
    after this runs. Returns True if enabled, False if skipped (no
    API key set) — safe to call in every environment, including a
    clone of this repo with no LangSmith account, since it just
    no-ops instead of raising.
    """
    api_key = os.environ.get("LANGSMITH_API_KEY")
    if not api_key:
        logger.info("No LANGSMITH_API_KEY set — tracing disabled, app runs normally.")
        return False

    os.environ["LANGCHAIN_TRACING_V2"] = "true"
    os.environ["LANGCHAIN_API_KEY"] = api_key
    os.environ["LANGCHAIN_PROJECT"] = project_name

    logger.info(f"LangSmith tracing enabled for project '{project_name}'.")
    return True
