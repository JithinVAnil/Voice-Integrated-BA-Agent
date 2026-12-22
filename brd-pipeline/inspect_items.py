"""Inspect stored conversation items: where does the download URL actually live?

Answers one question for the 'do not read the link aloud' change:
is the URL only in an assistant MESSAGE (which gets spoken), or is it also
held somewhere else (an mcp_call / tool response) that the chat can render
without the agent having to say it?

Run:  python inspect_items.py
"""

from __future__ import annotations

import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")

from fetch_conversation import (  # noqa: E402
    AGENT_NAME,
    _content_text,
    _open_client,
    list_conversations,
)


def main() -> int:
    convs = list_conversations(limit=12)
    client = _open_client()
    try:
        for c in convs:
            try:
                items = list(
                    client.voice_agents.conversations.list_items(
                        AGENT_NAME, c["id"], order="asc"
                    )
                )
            except Exception:
                continue
            calls = [i for i in items if getattr(i, "type", None) == "mcp_call"]
            gen = [i for i in calls if getattr(i, "name", None) == "generate_brd"]
            if not gen:
                continue
            print("=" * 72)
            print(
                c["created_at"],
                c["id"][:36],
                "| calls:",
                [getattr(i, "name", None) for i in calls],
            )
            for i in items:
                t = getattr(i, "type", None)
                if t == "message":
                    txt = _content_text(i) or ""
                    has_url = "http" in txt.lower()
                    print(
                        f"  [message/{getattr(i, 'role', None)}]"
                        f"{'  <-- CONTAINS URL' if has_url else ''}"
                        f" {txt[:200]!r}"
                    )
                elif t == "mcp_call":
                    print(
                        f"  [mcp_call] {getattr(i, 'name', None)} "
                        f"args={str(getattr(i, 'arguments', ''))[:80]!r} "
                        f"response_id={getattr(i, 'response_id', None)}"
                    )
                else:
                    print(f"  [{t}] keys={sorted(vars(i).keys()) if hasattr(i, '__dict__') else '?'}")
            return 0
    finally:
        client.close()
    print("no conversation with a generate_brd call found in the last 12")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
