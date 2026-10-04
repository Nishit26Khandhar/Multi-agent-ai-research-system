"""
Settings — centralized configuration for the whole system.

Why this file exists even in Milestone 1: every agent/tool that reads
an API key currently does `os.environ.get(...)` directly. That's fine
in isolation, but as soon as we have 10 tools and 10 agents, scattered
env var access becomes hard to audit ("which keys does this system
actually need?") and hard to test (can't easily inject fake config).

This module is the single source of truth for configuration. It loads
.env once, validates what's required, and exposes typed settings.
Agents/tools can keep using os.environ directly for now (Milestone 1
pragmatism), but as we harden the system in Phase 5, this is where
things like config validation, environment-specific overrides
(dev/staging/prod), and secrets management will centralize.
"""

import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    # --- LLM ---
    # Groq (free, OpenAI-compatible endpoint) replaces OpenAI for chat
    # calls. Embeddings run locally via HuggingFace/sentence-transformers
    # since Groq has no embeddings endpoint — see knowledge/vectorstore
    # and memory/long_term_memory, which set that up directly.
    groq_api_key: str
    llm_model: str = "openai/gpt-oss-120b"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"

    # --- Search ---
    tavily_api_key: str = ""

    # --- API layer (Phase 5.4) ---
    # The key clients must present to call this system's own API —
    # distinct from GROQ_API_KEY/TAVILY_API_KEY, which are keys
    # THIS system uses to call OTHERS. Optional so local dev without
    # an API layer isn't forced to set it.
    app_api_key: str = ""
    rate_limit_per_minute: int = 5

    # --- Tuning knobs (safe defaults for Milestone 1) ---
    planner_temperature: float = 0.0
    report_temperature: float = 0.3
    max_search_results_per_subtask: int = 3
    scrape_top_n: int = 2
    scraper_max_chars: int = 8000


def load_settings() -> Settings:
    """
    Load and validate settings from environment variables.

    Raises a clear error immediately at startup if required keys are
    missing, rather than letting the graph run partway and fail
    inside some node with a less obvious stack trace.
    """
    groq_key = os.environ.get("GROQ_API_KEY")
    tavily_key = os.environ.get("TAVILY_API_KEY")

    missing = []
    if not groq_key:
        missing.append("GROQ_API_KEY")
    if not tavily_key:
        missing.append("TAVILY_API_KEY")

    if missing:
        raise EnvironmentError(
            f"Missing required environment variable(s): {', '.join(missing)}. "
            f"Copy .env.example to .env and fill in your keys."
        )

    return Settings(
        groq_api_key=groq_key,
        tavily_api_key=tavily_key,
        app_api_key=os.environ.get("APP_API_KEY", ""),
    )
