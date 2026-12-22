"""Probe: does a NEW session really resume a previous interview? (R3)

Naman told Devyani (21 Dec) that you can pause today and come back tomorrow
to continue. A new Foundry session normally has FRESH context, so this claim
must be verified before it is repeated in front of her.

Flow:
  session 1  -> short interview, capture 3 distinctive facts, then end
  session 2  -> "continue yesterday's interview" and ask a question that can
                ONLY be answered if session 1's answers were remembered

Run:  python probe_cross_session.py
"""

from __future__ import annotations

import asyncio
import re
import sys

import aiohttp
from azure.ai.projects.aio import AIProjectClient
from azure.core.pipeline.transport import AioHttpTransport
from azure.identity.aio import DefaultAzureCredential

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from agent_test_v3 import GREETING_TIMEOUT, Pump, URL_RE, _new_generate_urls, log_offset
from config import AGENT_NAME, PROJECT_ENDPOINT

# Distinctive facts planted in session 1 — nothing in the prompt or question
# bank contains them, so only genuine memory can reproduce them.
# A unique project name per run stops an EARLIER probe run from matching.
import secrets as _secrets

NONCE = _secrets.token_hex(3).upper()          # e.g. "A3F91C"
PROJECT = f"Helios-{NONCE}"                    # the name used to find it again

FACTS = [
    (f"I'm the project sponsor for the {PROJECT} project.", "sponsor"),
    ("Our baseline is 15 working days per BRD and the target is same day.", "15 working days"),
    ("The project code name we use internally is ZEBRA-7.", "ZEBRA-7"),
]

FOLLOWUP = (
    f"Welcome back. Please continue the {PROJECT} interview from yesterday. "
    "First, what project code name did I give you, what were the baseline and "
    "target turnaround I mentioned, and what role did I say I had?"
)

print(f"project under test: {PROJECT}  (unique this run)")

# The agent's first utterance is often a short "let me check what we have on
# file" while the tool runs; the real answer arrives as a LATER response.
# Wait for either the planted facts or an explicit refusal to guess.
ANSWER = (
    r"zebra-7|15 working|same[- ]day|sponsor|can'?t|cannot|don'?t have"
    r"|do(?:esn'?t| not) have|no (?:record|memory)|not available"
)


_docx_contains_cache: dict[str, bool] = {}


def _docx_contains(url: str, words) -> dict[str, bool]:
    """Download the generated .docx and check its text for each word."""
    import io
    import re as _re
    import zipfile

    import urllib.request

    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            data = r.read()
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            xml = z.read("word/document.xml").decode("utf-8", "replace")
        text = _re.sub(r"<[^>]+>", " ", xml).lower()
        out = {w: (w in text) for w in words}
    except Exception as exc:  # noqa: BLE001 — probe must never crash
        print(f"  (docx check failed: {exc})")
        out = {w: False for w in words}
    _docx_contains_cache.update(out)
    return out


async def _open(client) -> Pump:
    conn_cm = client.voice_agents.realtime.connect(agent_name=AGENT_NAME)
    conn = await conn_cm.__aenter__()
    pump = Pump(conn)
    pump.start()
    pump._cm = conn_cm  # keep for later __aexit__
    await pump.wait_session()
    return pump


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

        # ---------- SESSION 1 : plant the facts ----------
        print("=" * 70)
        print("SESSION 1 — plant distinctive facts")
        print("=" * 70)
        p1 = await _open(client)
        try:
            await p1.wait_completed(1, GREETING_TIMEOUT)  # consume greeting
            for text, needle in FACTS:
                reply = await p1.ask(text, 45.0)
                print(f"  say: {text[:70]}")
                print(f"  agent: {reply[:150]!r}")
                hit = needle.lower() in reply.lower()
                print(f"  -> acknowledged {needle!r}: {'YES' if hit else 'no'}")
            cid1 = p1.conversation_id
            print(f"\n  session 1 conversation_id = {cid1}")
            print("  session 1 CLOSED (hanging up)")
        finally:
            await p1._cm.__aexit__(None, None, None)

        await asyncio.sleep(8)  # let it store

        # ---------- SESSION 2 : ask to continue ----------
        print()
        print("=" * 70)
        print("SESSION 2 — fresh session, ask to resume")
        print("=" * 70)
        p2 = await _open(client)
        try:
            await p2.wait_completed(1, GREETING_TIMEOUT)
            reply = await p2.ask(FOLLOWUP, 120.0, wait_for=ANSWER, settle=8.0)
            print(f"  ask: {FOLLOWUP}")
            print(f"  agent: {reply!r}")

            low = reply.lower()
            checks = {
                "remembered code name ZEBRA-7": "zebra-7" in low,
                "remembered baseline 15 working days": "15 working" in low,
                "remembered target same day": ("same day" in low or "same-day" in low),
                "recalled sponsor role": "sponsor" in low,
            }
            print()
            print("-" * 70)
            for k, v in checks.items():
                print(f"  [{'PASS' if v else 'FAIL'}] {k}")
            remembered = sum(checks.values())
            print("-" * 70)
            if remembered == len(checks):
                print("RESULT: RESUME WORKS — cross-session memory confirmed")
            elif remembered == 0:
                print("RESULT: NO RESUME — fresh context, claim must be withdrawn")
            else:
                print(f"RESULT: PARTIAL ({remembered}/{len(checks)}) — do not claim resume")
            print(f"  conversation_id = {p2.conversation_id}")

            # ---------- SESSION 2 (cont) : add points, then generate ----------
            # The second half of the claim: load yesterday's interview, add
            # something new, and generate the BRD in THIS session.
            print()
            print("=" * 70)
            print("SESSION 2 (cont) — add two requirements, then generate")
            print("=" * 70)
            ADD = (
                "I want to add two more requirements: notifications must go to "
                "email and Slack, and the report must be exportable to PDF. "
                "That is everything from me — the interview is finished. "
                "Please add those to the BRD and generate the document now."
            )
            # Prompt v17: the URL is never spoken, so wait for the
            # announcement and then prove the document from the server log.
            off = log_offset()
            reply = await p2.ask(
                ADD,
                300.0,
                wait_for=r"(ready as a DRAFT|stays valid for 7|valid for 7 days)",
                settle=15.0,
            )
            print(f"  say: {ADD}")
            print(f"  agent: {reply!r}")
            spoken_url = bool(URL_RE.search(reply))
            urls = _new_generate_urls(off)
            has_doc = bool(urls)
            url = urls[-1] if urls else ""
            print()
            print("-" * 70)
            print(
                f"  [{'PASS' if has_doc else 'FAIL'}] document generated in the SAME session"
                f" ({len(urls)} in server log)"
            )
            print(
                f"  [{'PASS' if not spoken_url else 'FAIL'}] "
                "URL shown in chat, never spoken"
            )
            low2 = reply.lower()
            print(
                f"  [{'PASS' if 'add' in low2 else 'FAIL'}] "
                "agent acknowledged adding the points"
            )
            if url:
                print("  link:", url[:110])
                # The real proof: does the DOCUMENT contain the added points?
                in_doc = _docx_contains(url, ("slack", "pdf"))
                for word in ("slack", "pdf"):
                    print(
                        f"  [{'PASS' if in_doc.get(word) else 'FAIL'}] "
                        f"generated BRD contains {word!r}"
                    )
            print("-" * 70)
            doc_ok = all(_docx_contains_cache.values()) if url else False
            ok = has_doc and not spoken_url and doc_ok
            print(f"RESULT: {'ADD + GENERATE WORKS' if ok else 'ADD + GENERATE INCOMPLETE'}")
        finally:
            await p2._cm.__aexit__(None, None, None)

    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
