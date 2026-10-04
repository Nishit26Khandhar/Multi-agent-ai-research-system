# Multi-Agent AI Research System

A production-grade, multi-agent research assistant built with **LangChain** and
**LangGraph**. Give it a question — it plans, searches the web, checks an internal
knowledge base, fact-checks its own findings, and produces a verified, cited research
report through a pipeline of eight specialized AI agents.

---

## Overview

Most AI research tools make a single LLM call and hope for the best. This system
instead splits research into discrete stages — planning, searching, retrieving,
analyzing, verifying, critiquing, citing, and reporting — each handled by a
dedicated agent with a single responsibility. The agents are orchestrated as a
LangGraph state machine with real conditional branching: a low-confidence answer
triggers an automatic re-search loop (capped, so it can't run forever), and answers
that are still low-confidence after retries are routed to a human approval gate
before being finalized.

The system is also hardened for real-world use: retry logic that distinguishes
recoverable failures from permanent ones, structured logging, disk-persisted
conversation memory, semantic long-term memory, caching, parallel execution, a
versioned/authenticated/rate-limited HTTP API, and an evaluation layer that measures
both system health (latency, success rate) and answer quality (faithfulness,
citation accuracy).

## 🚧 Current Status

The core multi-agent research system is implemented.

### Completed
- 8-agent LangGraph workflow
- Web research
- RAG knowledge layer
- Verification & critique
- Citation checking
- Memory
- Caching
- Parallel execution
- FastAPI API
- Evaluation layer

### Currently In Progress
- Docker containerization
- CI/CD
- Production monitoring & tracing
- PostgreSQL
- Redis
- Final deployment

---

## Architecture

```
                              User Query
                                  │
                                  ▼
                          ┌───────────────┐
                          │ Planner Agent │  → breaks query into subtasks
                          └───────┬───────┘
                                  ▼
                          ┌───────────────┐
                          │ Search Agent  │  → web search + scrape (parallel)
                          └───────┬───────┘
                                  ▼
                          ┌───────────────┐
                          │  RAG Agent    │  → retrieves from knowledge base
                          └───────┬───────┘
                                  ▼
                          ┌───────────────┐
                          │Analysis Agent │  → organizes findings, finds patterns
                          └───────┬───────┘
                                  ▼
                          ┌───────────────────┐
                          │ Verification Agent│  → fact-checks, scores confidence
                          └─────────┬─────────┘
                                    │
                    ┌───────────────┴───────────────┐
              LOW confidence                   MEDIUM/HIGH
           (retries remaining)              (or retries exhausted)
                    │                                │
                    ▼                                ▼
              back to Search              ┌────────────────┐
                                           │  Critic Agent  │  → checks completeness
                                           └────────┬───────┘
                                                     ▼
                                           ┌────────────────┐
                                           │ Citation Agent │  → formats references
                                           └────────┬───────┘
                                                     ▼
                                           ┌────────────────┐
                                           │  Report Agent  │  → final assembly
                                           └────────┬───────┘
                                                     ▼
                                           ┌────────────────┐
                                           │ Human Approval │  → gate for low-confidence
                                           └────────┬───────┘
                                                     ▼
                                             Final Response
```

**Knowledge Layer** (feeds the RAG Agent):
```
PDF/Text → Loader → Chunker → Embeddings → Chroma Vector Store → Retriever → Reranker
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| Orchestration | LangGraph (`StateGraph`, conditional edges, streaming) |
| LLM Framework | LangChain (`langchain-openai`, `langchain-core`) |
| LLM | OpenAI `gpt-5.4-mini` |
| Embeddings | OpenAI `text-embedding-3-small` |
| Vector Store | Chroma (persistent, on-disk) |
| Reranking | Local cross-encoder (`sentence-transformers`, CPU-only, zero API cost) |
| Web Search | Tavily API |
| Web Scraping | `trafilatura` |
| Resilience | `tenacity` (retry with exponential backoff) |
| API Layer | FastAPI + `slowapi` (rate limiting) + Uvicorn |
| Evaluation | RAGAS (LLM-judged), custom structural metrics, rule-based citation checking |

---

## Features

### Core Pipeline
- 8 specialized agents, each with one clear responsibility
- Real conditional routing: low-confidence verification triggers an automatic
  re-search loop (max 2 retries, so it always terminates)
- Human-in-the-loop approval gate for answers that remain low-confidence
- Full Knowledge Layer: PDF/text ingestion → chunking → persistent vector search →
  cross-encoder reranking

### Reliability & Performance
- Retry logic that distinguishes **transient** failures (network blips, real rate
  limits — retried automatically) from **permanent** ones (bad API key, exhausted
  quota — fails fast instead of wasting time)
- Structured logging with per-run tracing (every log line tagged with a run ID)
- TTL-based caching to avoid redundant search calls
- Parallel subtask research (multi-threaded — measured ~3x speedup over sequential)

### Memory
- Short-term: disk-persisted conversation history per session, for multi-turn
  follow-up questions
- Long-term: semantic search over all past research across every session

### API
- FastAPI app with versioned routes (`/v1/...`)
- API key authentication (optional — off by default for local dev)
- Per-client rate limiting
- Both synchronous (`/v1/research`) and streaming (`/v1/research/stream`, Server-Sent
  Events) endpoints
- Unauthenticated `/health` endpoint for infra health checks

### Evaluation
- **Structural metrics** (free, no LLM call): per-node latency, tool/agent success
  rate, end-to-end success rate
- **Citation accuracy checker** (free, rule-based): flags any cited source that
  doesn't actually exist in the gathered evidence — catches hallucinated citations
- **RAGAS quality metrics** (LLM-judged): faithfulness, answer relevancy, context
  precision/recall

---

## Project Structure

```
multi-agent-research-system/
├── requirements.txt
├── .env.example
├── README.md
└── src/
    ├── main.py                    # CLI entry point
    ├── config/settings.py         # centralized config + env validation
    ├── graph/
    │   ├── state.py               # shared state schema (ResearchState)
    │   ├── nodes.py                # agent → LangGraph node adapters
    │   ├── workflow.py             # the compiled StateGraph
    │   └── routing.py              # conditional routing logic
    ├── agents/
    │   ├── planner_agent.py
    │   ├── search_agent.py
    │   ├── rag_agent.py
    │   ├── analysis_agent.py
    │   ├── verification_agent.py
    │   ├── critic_agent.py
    │   ├── citation_agent.py
    │   └── report_agent.py
    ├── tools/
    │   ├── search/web_search_tool.py
    │   └── scraping/web_scraper_tool.py
    ├── knowledge/
    │   ├── loaders/document_loader.py
    │   ├── chunking/text_chunker.py
    │   ├── vectorstore/persistent_store.py
    │   └── reranker/reranker.py
    ├── memory/
    │   ├── session_manager.py
    │   └── long_term_memory.py
    ├── cache/query_cache.py
    ├── utils/
    │   ├── logging_config.py
    │   └── retry.py
    ├── evaluation/
    │   ├── metrics.py
    │   ├── citation_checker.py
    │   └── ragas_eval.py
    └── api/main.py                 # FastAPI application
```

---

## Setup

### 1. Prerequisites
- Python 3.11+
- An [OpenAI API key](https://platform.openai.com/api-keys) with available credit
- A [Tavily API key](https://tavily.com/) (free tier available)

### 2. Install dependencies
```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux

python -m pip install -r requirements.txt
```

### 3. Configure environment variables
```bash
copy .env.example .env        # Windows
# cp .env.example .env        # macOS/Linux
```
Edit `.env` and add your real keys:
```
OPENAI_API_KEY=....
TAVILY_API_KEY=....
APP_API_KEY=                   # optional — only needed to protect the API layer
```

---

## Usage

### Run a single query
```bash
cd src
python main.py "What is LangGraph and how does it differ from LangChain?"
```

### Run with quality evaluation (uses additional LLM-judge calls)
```bash
python main.py "your question" --evaluate
```

### Interactive multi-turn session
```bash
python main.py --session
```

### Run as an API server
```bash
uvicorn api.main:app --reload --port 8000
```
Then visit `http://localhost:8000/docs` for interactive API documentation, or:
```bash
curl -X POST http://localhost:8000/v1/research \
  -H "Content-Type: application/json" \
  -d '{"query": "What is LangGraph?"}'
```

---

## Testing Individual Components

Every module includes a standalone smoke test:
```bash
python -m graph.routing
python -m utils.retry
python -m cache.query_cache
python -m memory.session_manager
python -m evaluation.metrics
python -m evaluation.citation_checker
python -m tools.scraping.web_scraper_tool
python -m tools.search.web_search_tool
python -m knowledge.chunking.text_chunker
python -m knowledge.reranker.reranker
```
(Run from inside `src/`.) Several of these — routing, retry, caching, session
persistence, metrics, and citation checking — require no API keys at all and run
entirely locally.

---

## Design Decisions Worth Knowing

- **`ResearchState` uses `operator.add` reducers** on list fields from day one, even
  before parallel execution existed — this is what made adding parallel search later
  a safe, low-risk change rather than a redesign.
- **Verification and Critique are separate agents**, not one combined step —
  fact-accuracy and answer-completeness are genuinely different judgments, and
  conflating them into one prompt produces weaker results at both.
- **Retry logic distinguishes permanent from transient failures** — built directly
  from hitting a real OpenAI quota-exhaustion error during development; blind
  retry-on-everything would have wasted time retrying something no retry could fix.
- **The reranker runs locally**, not via a paid API — it's a small cross-encoder
  model that runs on CPU, keeping the retrieve-then-rerank pattern effectively free.

---

## Roadmap

- [x] Core 8-agent pipeline with conditional routing
- [x] Persistent Knowledge Layer (RAG)
- [x] Enterprise hardening (retry, logging, memory, caching, parallelism, API)
- [x] Evaluation layer (structural metrics, citation checking, RAGAS)
- [ ] Containerization (Docker)
- [ ] CI/CD pipeline
- [ ] Production monitoring/tracing (LangSmith / Arize Phoenix)
- [ ] PostgreSQL for structured session storage (currently JSON-on-disk)
- [ ] Redis for caching (currently in-memory)

---

## License

This project is for educational and portfolio purposes.