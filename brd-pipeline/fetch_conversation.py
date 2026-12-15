"""Step 1 — Fetch the stored conversation from Foundry.

STATUS: STUB — needs the agent's stored-conversation API.
        Get it from: Foundry -> Agents -> voice-to-requirements-agent -> </> Get code
        The agent runs with store:true, so transcripts exist; we just need the
        retrieval call (agent id + thread/conversation id -> messages).

Replace `fetch_conversation()` with the real API call when the sample arrives.
Everything downstream consumes the returned list of turns, so the rest of the
pipeline does not change.
"""

from __future__ import annotations

import json
from pathlib import Path

from config import FOUNDRY_ENDPOINT  # noqa: F401  (used once the real fetch lands)


class FetchNotImplemented(NotImplementedError):
    """Raised while the real Foundry transcript API is not yet wired up."""


def fetch_conversation(discussion_id: str) -> list[dict]:
    """Return conversation turns for a stored discussion.

    Contract (keep this shape):
        [{"speaker": "AI_AGENT" | "STAKEHOLDER", "content": "...", "created_at": "..."}]
    """
    raise FetchNotImplemented(
        "Wire this to the Foundry stored-conversation API "
        "(sample from the agent's </> Get code). "
        "Until then, use load_local_transcript()."
    )


def load_local_transcript(path: str | Path) -> list[dict]:
    """Load a locally saved transcript JSON — used for development and tests."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("turns") or data.get("messages") or []
    return data


def transcript_to_text(turns: list[dict]) -> str:
    """Flatten turns into a single transcript string for the structuring LLM."""
    lines = []
    for turn in turns:
        speaker = turn.get("speaker", "UNKNOWN")
        content = (turn.get("content") or "").strip()
        if content:
            lines.append(f"{speaker}: {content}")
    return "\n".join(lines)
