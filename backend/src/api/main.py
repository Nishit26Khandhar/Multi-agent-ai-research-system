"""
FastAPI Application — Phase 5.4 + Phase 7 additions.

Exposes the LangGraph research pipeline as an HTTP API with:
  - API key authentication (X-API-Key header)
  - Rate limiting (per-client, via slowapi)
  - API versioning (all routes under /v1)
  - Streaming (Server-Sent Events showing each graph node as it completes)
  - CORS (Phase 7) — required so the React frontend, served from a
    different origin (port/host) than this API, can call it from the
    browser at all. Without this, every fetch() from the frontend is
    blocked by the browser regardless of Docker/K8s.
  - LangSmith tracing (Phase 7) — traces every agent/tool call
    automatically once enabled, no changes needed anywhere in graph/
    or agents/.

Run locally with:
    uvicorn api.main:app --reload --port 8000
"""

import time
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import json

from config.settings import load_settings
from graph.workflow import build_workflow
from graph.state import ResearchState
from utils.logging_config import configure_logging, new_run_id, get_logger
from observability.langsmith_setup import enable_tracing

configure_logging()
logger = get_logger(__name__)

settings = load_settings()
enable_tracing()  # no-ops safely if LANGSMITH_API_KEY isn't set

# --- Rate limiting setup ---
limiter = Limiter(key_func=get_remote_address)

app = FastAPI(
    title="Multi-Agent AI Research System",
    description="LangGraph-orchestrated multi-agent research pipeline",
    version="1.0.0",
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS — "*" is fine for a local demo/portfolio deployment where the
# frontend talks to the backend over plain HTTP on your own machine.
# If you ever deploy this publicly with real users, tighten this to
# your actual frontend origin(s) instead of "*".
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def verify_api_key(x_api_key: str = Header(default="")) -> None:
    """
    Dependency enforcing API key auth on protected routes.

    Only enforced if APP_API_KEY is actually configured — this keeps
    local development frictionless (no key required) while still
    letting you turn on real auth by setting APP_API_KEY in .env,
    without needing two different code paths.
    """
    if settings.app_api_key and x_api_key != settings.app_api_key:
        logger.warning("Rejected request: invalid or missing API key")
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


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


@app.get("/health")
def health_check():
    """
    Unauthenticated, unversioned health check — deliberately outside
    /v1 and outside auth, since load balancers / orchestrators (e.g.
    Kubernetes liveness probes, Phase 7 scope) need to hit this
    without needing an API key, and a health check endpoint changing
    across API versions would break infra tooling unnecessarily.
    """
    return {"status": "ok"}


@app.post("/v1/research", dependencies=[])
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
def research(request: Request, body: dict, x_api_key: str = Header(default="")):
    """
    Run a research query synchronously and return the full final
    report + pipeline metadata as JSON.

    Body: {"query": "your research question"}

    Note: this blocks until the full pipeline (potentially 8+ LLM
    calls across Analysis/Verification/Critic/Citation/Report, plus
    web search/scraping) completes — for a chat-like experience where
    the user sees progress incrementally instead of waiting in
    silence, see /v1/research/stream below.
    """
    verify_api_key(x_api_key)

    query = body.get("query", "").strip()
    if not query:
        raise HTTPException(status_code=400, detail="'query' field is required")

    run_id = new_run_id()
    logger.info(f"API request received: '{query}'")

    app_graph = build_workflow()
    final_state = app_graph.invoke(build_initial_state(query))

    return JSONResponse(
        {
            "run_id": run_id,
            "query": query,
            "subtasks": final_state["subtasks"],
            "confidence_level": final_state["confidence_level"],
            "retry_count": final_state["retry_count"],
            "human_approved": final_state["human_approved"],
            "final_report": final_state["final_report"],
            "citations": final_state["citations"],
        }
    )


@app.post("/v1/research/stream")
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
def research_stream(request: Request, body: dict, x_api_key: str = Header(default="")):
    """
    Streaming variant — emits a Server-Sent Event each time a graph
    node completes, so a client can show live progress ("Planning...",
    "Searching...", "Analyzing...") instead of one long silent wait.

    Uses LangGraph's own `.stream()` method (not a hand-rolled polling
    loop) — LangGraph natively yields state updates node-by-node as
    the graph executes, which is exactly the granularity we want to
    surface to a client.
    """
    verify_api_key(x_api_key)

    query = body.get("query", "").strip()
    if not query:
        raise HTTPException(status_code=400, detail="'query' field is required")

    run_id = new_run_id()
    logger.info(f"API streaming request received: '{query}'")

    def event_generator():
        try:
            app_graph = build_workflow()
            initial_state = build_initial_state(query)

            for step_output in app_graph.stream(initial_state):
                # step_output is a dict like {"planner": {...state updates...}}
                for node_name, updates in step_output.items():
                    updates = updates or {}
                    event = {
                        "run_id": run_id,
                        "node": node_name,
                        "current_step": updates.get("current_step"),
                        # The frontend reads evt.data to build the report,
                        # sources and confidence badge. Without this field
                        # the UI shows "No report was produced."
                        "data": updates,
                    }
                    yield f"data: {json.dumps(event, default=str)}\n\n"

            yield f"data: {json.dumps({'run_id': run_id, 'node': 'done'})}\n\n"
        except Exception as exc:  # surface the real error to the UI
            logger.error(f"Stream failed: {exc}")
            yield f"data: {json.dumps({'run_id': run_id, 'node': 'error', 'error': str(exc)})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


if __name__ == "__main__":
    # Quick manual smoke test — run with: python -m api.main
    # This just verifies the app builds and routes register correctly;
    # it does NOT start a live server (use uvicorn for that) or hit
    # any external API.
    print("Registered routes:")
    for route in app.routes:
        methods = getattr(route, "methods", None)
        print(f"  {methods} {route.path}")
