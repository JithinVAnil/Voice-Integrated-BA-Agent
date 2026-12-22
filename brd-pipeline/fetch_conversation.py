"""Step 1 — Fetch the stored conversation from Foundry.

STATUS: WIRED (17 Dec 2026) — uses the voice-agent stored-conversation API
(sdk azure-ai-projects 2.12.0):

    client.voice_agents.conversations.get(agent_name, conversation_id)
    client.voice_agents.conversations.list_items(agent_name, conversation_id)

Requires the session's effective `store` setting to be true (inherited from the
agent definition or set on the WebSocket session). Auth: DefaultAzureCredential
(`az login`).

Contract (unchanged — downstream pipeline does not care where turns came from):
    fetch_conversation(discussion_id) ->
        [{"speaker": "AI_AGENT" | "STAKEHOLDER", "content": "...", "created_at": "..."}]
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from azure.identity import DefaultAzureCredential

from config import AGENT_NAME, PROJECT_ENDPOINT


class ConversationNotFound(RuntimeError):
    """The discussion id does not exist among the agent's stored conversations."""


def _open_client():
    from azure.ai.projects import AIProjectClient

    return AIProjectClient(endpoint=PROJECT_ENDPOINT, credential=DefaultAzureCredential())


def _content_text(item) -> str:
    """Join the text of a message block.

    Voice sessions store audio items: content blocks carry `transcript`
    (output_audio / input_audio); plain text items carry `text`.
    """
    parts = []
    for block in getattr(item, "content", None) or []:
        if isinstance(block, dict):
            text = block.get("text") or block.get("transcript")
        else:
            text = getattr(block, "text", None) or getattr(block, "transcript", None)
        if text:
            parts.append(text)
    return "\n".join(parts).strip()


def _iso(value) -> str | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.isoformat()
    return str(value)


def fetch_conversation(discussion_id: str) -> list[dict]:
    """Pull a stored voice conversation from Foundry and normalise it to turns."""
    client = _open_client()
    try:
        conversations = client.voice_agents.conversations
        try:
            conv = conversations.get(AGENT_NAME, discussion_id)
        except Exception as exc:
            try:
                available = [
                    f"{c.id}  (created {_iso(getattr(c, 'created_at', None))})"
                    for c in conversations.list(AGENT_NAME, limit=10)
                ]
            except Exception:
                available = []
            listing = "\n  ".join(available) or "  (none stored)"
            raise ConversationNotFound(
                f"Conversation '{discussion_id}' not found for agent '{AGENT_NAME}'.\n"
                f"Stored conversations:\n  {listing}\n"
                "Check Foundry -> Agents -> voice-to-requirements-agent -> Conversations."
            ) from exc

        # list_items returns the complete ordered conversation history (asc = oldest first)
        try:
            items = list(conversations.list_items(AGENT_NAME, discussion_id, order="asc"))
        except Exception:
            items = list(conversations.list_items(AGENT_NAME, discussion_id))
            items.reverse()  # default page order is newest-first
        session_start = _iso(getattr(conv, "created_at", None))
    finally:
        client.close()

    turns: list[dict] = []
    for item in items:
        if getattr(item, "type", None) != "message":
            continue  # function calls / other item types carry no transcript text
        speaker = {"assistant": "AI_AGENT", "user": "STAKEHOLDER"}.get(
            getattr(item, "role", None)
        )
        if speaker is None:
            continue
        content = _content_text(item)
        if not content:
            continue
        turns.append({
            "speaker": speaker,
            "content": content,
            # items often omit created_at — fall back to the conversation start
            "created_at": _iso(getattr(item, "created_at", None)) or session_start,
        })

    if not turns:
        raise ConversationNotFound(
            f"Conversation '{discussion_id}' exists "
            f"(status={getattr(conv, 'status', '?')}) but yielded no transcript text "
            f"({len(items)} items checked)."
        )
    return turns


def list_conversations(limit: int = 10) -> list[dict]:
    """Discover stored conversation ids (for picking a --discussion value).

    `limit` must be enforced HERE: iterating the SDK page object auto-pages
    through the entire history (134 conversations took ~38s), which blows the
    Foundry tool-call timeout and makes the agent report the tool as failed.
    """
    client = _open_client()
    try:
        page = client.voice_agents.conversations.list(
            AGENT_NAME, limit=max(1, int(limit)), order="desc"
        )
        out = []
        for c in page:  # newest first; stop at `limit`
            out.append(
                {
                    "id": c.id,
                    "status": str(getattr(c, "status", None)),
                    "created_at": _iso(getattr(c, "created_at", None)),
                }
            )
            if len(out) >= max(1, int(limit)):
                break
        return out
    finally:
        client.close()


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


if __name__ == "__main__":
    for conv in list_conversations():
        print(f"{conv['id']}  [{conv['status']}]  {conv['created_at']}")
