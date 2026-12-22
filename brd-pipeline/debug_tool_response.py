"""Debug: where is the download_url stored after generate_brd runs?

The suite's G-checks must pull the URL out of the tool's RESPONSE (the agent
no longer speaks it). This dumps every response and item for a conversation
so the extraction is written against reality, not guesswork.

Run:  python debug_tool_response.py <conversation_id>
"""

from __future__ import annotations

import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")

from fetch_conversation import AGENT_NAME, _content_text, _open_client  # noqa: E402


def dump(obj, depth=0, label="") -> str:
    pad = "  " * depth
    lines = [f"{pad}{label}{type(obj).__name__}"]
    data = getattr(obj, "_data", None)
    if isinstance(data, dict):
        for k, v in data.items():
            s = str(v)
            if len(s) > 300:
                s = s[:300] + "..."
            lines.append(f"{pad}  {k} = {s}")
    else:
        s = str(obj)
        lines.append(f"{pad}  {s[:600]}")
    return "\n".join(lines)


def main() -> int:
    cid = sys.argv[1] if len(sys.argv) > 1 else ""
    if not cid:
        print("usage: python debug_tool_response.py <conversation_id>")
        return 2

    client = _open_client()
    try:
        convs = client.voice_agents.conversations

        print("=" * 72)
        print("RESPONSES")
        try:
            resps = list(convs.list_responses(AGENT_NAME, cid, limit=20))
            for r in resps:
                print(dump(r, 0, f"resp id={getattr(r, 'id', '?')} "))
        except Exception as exc:
            print("list_responses FAILED:", exc)

        print("=" * 72)
        print("ITEMS (types + text)")
        items = list(convs.list_items(AGENT_NAME, cid, order="asc"))
        for i in items:
            t = getattr(i, "type", None)
            txt = _content_text(i)
            print(f"  type={t!r:18} text={txt[:70]!r}")
            data = getattr(i, "_data", None)
            if isinstance(data, dict) and t == "mcp_call":
                for k in ("name", "arguments", "response_id", "output", "result"):
                    if k in data:
                        print(f"      {k} = {str(data[k])[:400]}")

        print("=" * 72)
        print("RESPONSE ITEMS per response (looking for the tool output / URL)")
        for r in resps:
            rid = getattr(r, "id", None)
            if not rid:
                continue
            try:
                ritems = list(convs.list_response_items(AGENT_NAME, cid, rid))
            except Exception as exc:
                print(f"  {rid}: FAILED {exc}")
                continue
            for ri in ritems:
                t = getattr(ri, "type", None)
                txt = _content_text(ri)
                data = getattr(ri, "_data", None)
                print(f"  {rid} type={t!r} text={txt[:80]!r}")
                if isinstance(data, dict):
                    for k, v in data.items():
                        s = str(v)
                        if "http" in s or k in ("output", "result", "name"):
                            print(f"      {k} = {s[:500]}")
    finally:
        client.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
