"""
Session Manager — short-term memory + session tracking.

Role: track a conversation's history (past query/report pairs) within
a session, so a follow-up question like "compare that with X" has
context from earlier turns. Also tracks basic session metadata.

Why disk-persisted JSON, not a real database: this system doesn't
have Postgres wired in yet (that's Phase 7 — Production Deployment,
per your original roadmap's architecture diagram). A JSON file is a
reasonable "walking skeleton" persistence layer — durable across
restarts, zero infra to stand up, and trivially swappable for a real
DB later since this class's public interface (create_session,
add_exchange, get_history) wouldn't need to change, only its
internals.

Why this is "short-term" memory specifically: it holds a bounded
window (MAX_HISTORY_TURNS) of the MOST RECENT exchanges, not
everything ever said — analogous to human working memory. Long-term
memory (semantic search over ALL past research, regardless of
session) is a separate concern, handled by long_term_memory.py.
"""

import os
import json
import uuid
from datetime import datetime, timezone
from typing import Optional
from utils.logging_config import get_logger

logger = get_logger(__name__)

MAX_HISTORY_TURNS = 5  # how many past exchanges to retain per session


class SessionManager:
    """Manages sessions and their short-term conversation history."""

    def __init__(self, storage_path: str = "./sessions.json"):
        self.storage_path = storage_path
        self._sessions: dict = self._load()

    def _load(self) -> dict:
        if os.path.exists(self.storage_path):
            try:
                with open(self.storage_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except (json.JSONDecodeError, OSError) as e:
                logger.warning(f"Could not load sessions file, starting fresh: {e}")
        return {}

    def _save(self) -> None:
        try:
            with open(self.storage_path, "w", encoding="utf-8") as f:
                json.dump(self._sessions, f, indent=2)
        except OSError as e:
            # Fail soft: an inability to persist shouldn't crash an
            # in-progress conversation, just means history won't
            # survive a restart. Logged loudly so it's not silently lost.
            logger.error(f"Could not save sessions to disk: {e}")

    def create_session(self) -> str:
        """Create a new session and return its ID."""
        session_id = str(uuid.uuid4())
        self._sessions[session_id] = {
            "created_at": datetime.now(timezone.utc).isoformat(),
            "history": [],
        }
        self._save()
        logger.info(f"Created new session: {session_id}")
        return session_id

    def session_exists(self, session_id: str) -> bool:
        return session_id in self._sessions

    def add_exchange(self, session_id: str, query: str, report: str) -> None:
        """
        Record a query/report pair in the session's history.

        Trims to MAX_HISTORY_TURNS automatically — this keeps prompts
        that later include history bounded in size rather than
        growing unboundedly across a long session, which would
        eventually blow past context limits and inflate token costs.
        """
        if session_id not in self._sessions:
            raise KeyError(f"Unknown session_id: {session_id}")

        self._sessions[session_id]["history"].append(
            {
                "query": query,
                "report": report,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        )
        # Keep only the most recent N turns.
        self._sessions[session_id]["history"] = self._sessions[session_id]["history"][
            -MAX_HISTORY_TURNS:
        ]
        self._save()

    def get_history(self, session_id: str) -> list[dict]:
        """Returns the session's recent history, oldest first."""
        if session_id not in self._sessions:
            return []
        return self._sessions[session_id]["history"]

    def format_history_for_prompt(self, session_id: str) -> str:
        """
        Format history as plain text suitable for injecting into an
        agent's prompt (e.g. PlannerAgent, so it can understand
        follow-up questions in context).
        """
        history = self.get_history(session_id)
        if not history:
            return "(No prior conversation in this session.)"

        lines = []
        for turn in history:
            lines.append(f"Previous question: {turn['query']}")
            lines.append(f"Previous answer (summary): {turn['report'][:300]}...")
        return "\n".join(lines)


if __name__ == "__main__":
    # Quick manual smoke test — run with: python -m memory.session_manager
    # No API key needed — pure local file I/O.
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "test_sessions.json")
        manager = SessionManager(storage_path=path)

        sid = manager.create_session()
        assert manager.session_exists(sid)

        manager.add_exchange(sid, "What is LangGraph?", "LangGraph is a library for...")
        manager.add_exchange(sid, "How does it compare to CrewAI?", "CrewAI differs by...")

        history = manager.get_history(sid)
        print(f"Session {sid} has {len(history)} turns")
        print(manager.format_history_for_prompt(sid))

        # Verify persistence: reload from disk into a new manager instance
        manager2 = SessionManager(storage_path=path)
        assert manager2.session_exists(sid)
        assert len(manager2.get_history(sid)) == 2
        print("\nPersistence check passed — history survived reload from disk.")
