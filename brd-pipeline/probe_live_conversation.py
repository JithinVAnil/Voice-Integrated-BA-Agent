"""Probe (Devynai R1): can we fetch a conversation WHILE the session is open?

Opens a realtime session, sends one text turn, waits for the agent's reply,
then — WITHOUT closing the session — tries fetch_conversation(cid).

If that returns turns -> same-session BRD generation needs NO payload change.
If it fails -> we need the transcript_text tool param (Option B).

Run:  python probe_live_conversation.py
"""

from __future__ import annotations

import asyncio
import sys

import aiohttp
from azure.ai.projects.aio import AIProjectClient
from azure.ai.projects.models import (
    RealtimeClientEventConversationItemCreate,
    RealtimeClientEventResponseCreate,
    RealtimeConversationItemMessageUser,
    RealtimeConversationItemMessageUserContent,
)
from azure.core.pipeline.transport import AioHttpTransport
from azure.identity.aio import DefaultAzureCredential

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from agent_test_v3 import Pump  # reuse the event pump
from config import AGENT_NAME, PROJECT_ENDPOINT
from fetch_conversation import fetch_conversation, list_conversations


async def main() -> int:
    credential = DefaultAzureCredential()
    transport = AioHttpTransport(
        session=aiohttp.ClientSession(
            auto_decompress=False,
            headers={"Accept-Encoding": "gzip, deflate"},
        )
    )

    async with credential, AIProjectClient(
        endpoint=PROJECT_ENDPOINT,
        credential=credential,
        allow_preview=True,
        transport=transport,
    ) as client:
        print("[1] opening a live realtime session ...")
        async with client.voice_agents.realtime.connect(agent_name=AGENT_NAME) as conn:
            pump = Pump(conn)
            pump.start()
            await pump.wait_session()
            cid = pump.conversation_id
            print(f"    conversation_id = {cid}")
            print(f"    session is STILL OPEN (not closed)")

            # consume the auto-greeting, then ask one real question
            await pump.wait_completed(1, 30.0)
            print("[2] sending a text turn ...")
            reply = await pump.ask(
                "I'm the project sponsor. What business problem is this project addressing?",
                45.0,
            )
            print(f"    agent replied: {reply[:160]!r}")

            # ---- THE PROBE: fetch while the session is still open ----
            print("[3] fetch_conversation(cid) WHILE SESSION OPEN ...")
            try:
                turns = fetch_conversation(cid)
                print(f"    SUCCESS -> {len(turns)} turns")
                for t in turns[:6]:
                    print(f"      {t['speaker']}: {t['content'][:90]!r}")
            except Exception as exc:
                print(f"    FAILED -> {type(exc).__name__}: {exc}")

            print("[4] list_conversations() while open ...")
            for c in list_conversations(limit=5):
                print(f"      {c['id']}  [{c['status']}]  {c['created_at']}")

        # session closed here
        print("[5] session CLOSED — fetching again (baseline, should work)")
        await asyncio.sleep(6)
        try:
            turns = fetch_conversation(cid)
            print(f"    SUCCESS -> {len(turns)} turns (post-close)")
        except Exception as exc:
            print(f"    FAILED -> {type(exc).__name__}: {exc}")

    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
