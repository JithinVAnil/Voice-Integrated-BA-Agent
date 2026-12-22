"""BRD pipeline MCP server — lets the Foundry agent generate the BRD document itself.

This is the "BRD output in Foundry" piece: the agent calls these tools during a
session and hands the stakeholder a download link, all inside the Foundry portal.

Run:
    set MCP_API_KEY=<secret>                # required (rejects requests without it)
    set PUBLIC_BASE_URL=https://<tunnel>.devtunnels.ms
    python mcp_server.py                    # serves http://localhost:8000

Endpoints:
    POST /mcp                   MCP streamable-HTTP (key auth required)
    GET  /files/<token>/<name>  the generated .docx (unguessable token path)

Tools exposed to the agent:
    list_recent_conversations()  discover stored interview conversation ids
    generate_brd()               transcript -> BRD JSON -> .docx -> download link

Auth: DefaultAzureCredential (az login locally / managed identity in Azure) for
Foundry + gpt-5-1; no API keys in code.
"""

from __future__ import annotations

import json
import os
import secrets
import shutil
import sys
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from mcp.server.fastmcp import FastMCP
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse
from starlette.routing import Route

from fetch_conversation import (
    fetch_conversation,
    list_conversations,
    transcript_to_text,
)
from generate_docx import generate_docx
from structure import save_brd, structure_transcript

HERE = Path(__file__).resolve().parent
OUTPUT_DIR = HERE / "output"
DOWNLOAD_DIR = OUTPUT_DIR / "downloads"


def log(msg: str) -> None:
    """Timestamped line — uvicorn's own access log has no timestamps."""
    print(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} {msg}", flush=True)

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

API_KEY = os.getenv("MCP_API_KEY", "")
PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "http://localhost:8000").rstrip("/")

mcp = FastMCP(
    "brd-pipeline",
    stateless_http=True,
    json_response=True,  # plain JSON instead of SSE — simpler for hosted clients
)

# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------


@mcp.tool()
def list_recent_conversations(limit: int = 5) -> dict:
    """List the most recent stored interview conversations for this agent.

    Returns id, status and created_at for each. Use this to find the
    conversation id of the interview you just conducted, then pass it to
    generate_brd. Conversations only appear once the voice session has ended.
    """
    limit = max(1, min(int(limit or 5), 20))
    conversations = list_conversations(limit=limit)
    log(f"tool list_recent_conversations(limit={limit}) -> {len(conversations)} results")
    return {
        "agent": "voice-to-requirements-agent",
        "count": len(conversations),
        "conversations": conversations,
    }


@mcp.tool()
def generate_brd(conversation_id: str = "", transcript_text: str = "") -> dict:
    """Start generating the BRD Word document from an interview conversation.

    Returns EITHER the final result (with the download link) when the pipeline
    finishes within ~24 seconds, OR {"status": "running", "job_id": ...} if it
    is still going. In the running case, call get_brd_result with the job_id to
    collect the document — do not treat "running" as a failure.

    TWO WAYS TO SUPPLY THE CONVERSATION — pick the first that applies:

    1. transcript_text (PREFERRED, works DURING the live session): paste the
       conversation so far as plain text, one line per turn, speaker-labelled
       exactly as exchanged, e.g. "STAKEHOLDER: ...\\nAI_AGENT: ...". An
       in-progress conversation cannot be fetched from the server yet, so this
       is the only way to generate while the session is still open.
    2. conversation_id (only after the session has ended): pass a stored
       conversation id, or leave BOTH arguments empty to use the most recent
       completed conversation.

    The pipeline structures the transcript with gpt-5-1, validates it against
    the BRD JSON schema and fills the i-Connectresources Word template.

    The document is a DRAFT: every requirement status stays Pending
    Confirmation until the Steering Committee approves. Never present the
    output as approved.
    """
    cid = (conversation_id or "").strip()
    text = (transcript_text or "").strip()
    job_id = "job_" + secrets.token_urlsafe(9)
    _JOBS[job_id] = {
        "status": "running",
        "conversation_id": cid,
        "started": time.time(),
        "result": None,
    }
    thread = threading.Thread(
        target=_run_job,
        args=(job_id, cid, text),
        daemon=True,
        name=f"brd-{job_id}",
    )
    thread.start()
    log(
        f"job {job_id} started "
        f"({'inline transcript' if text else 'conv=' + (cid or '<most recent>')})"
    )

    # Wait for completion, but never hold the tool call longer than ~24s —
    # Foundry's MCP client times out at ~30s and would report a failure.
    if _wait_for_job(job_id, 24.0):
        return _JOBS[job_id]["result"]
    return {
        "ok": True,
        "status": "running",
        "job_id": job_id,
        "conversation_id": cid,
        "message": "Generation is still running. Call get_brd_result with this "
        "job_id to collect the document (typically another 1-3 minutes). If "
        "it returns status=running, call get_brd_result again — keep polling "
        "until it completes; never report failure while status is running.",
    }


@mcp.tool()
def load_previous_interview(query: str = "", conversation_id: str = "", limit: int = 5) -> dict:
    """Load a PREVIOUS interview so this session can continue it.

    Use this when the stakeholder wants to carry on an earlier conversation —
    "continue yesterday's Lineup Linux interview", "I want to add something to
    the Lineup Linux BRD", "same project as last time". An in-progress session
    has no memory of earlier ones, so the earlier transcript must be loaded
    explicitly.

    Arguments:
      query          project name or keywords to search for (preferred).
      conversation_id  exact id, if the stakeholder gave one.
      limit          how many recent conversations to scan (1-10).

    Returns:
      On a match: conversation_id, created_at, project_hints, turn count and
      `transcript_text` — the full conversation, speaker-labelled, ready to be
      quoted back and later passed to generate_brd as transcript_text.

      If nothing matches: `matched: false` plus `candidates` (id, created_at,
      excerpt) so the stakeholder can be asked which one they mean. Never guess.

    Read-only: this never generates a document and never modifies anything.
    """
    cid = (conversation_id or "").strip()
    q = (query or "").strip()
    limit = max(1, min(int(limit or 5), 10))
    t0 = time.monotonic()
    log(f"load_previous_interview ENTER query={q!r} conversation_id={cid!r} limit={limit}")

    if cid:
        try:
            turns = fetch_conversation(cid)
        except Exception as exc:
            log(f"load_previous_interview FAIL (conversation_id): {exc}")
            return {"ok": False, "matched": False, "error": str(exc)}
        res = _previous_result(cid, turns, matched_on="conversation_id")
        log(f"load_previous_interview EXIT in {time.monotonic() - t0:.1f}s")
        return res

    candidates = list_conversations(limit=limit)
    completed = [c for c in candidates if "COMPLETED" in str(c.get("status", "")).upper()]
    log(
        f"load_previous_interview: {len(candidates)} listed, {len(completed)} completed, "
        f"{time.monotonic() - t0:.1f}s elapsed"
    )
    if not completed:
        return {
            "ok": True,
            "matched": False,
            "message": "No completed interviews are stored yet.",
            "candidates": candidates,
        }

    # Generic words the stakeholder naturally adds ("continue yesterday's
    # Lineup Linux interview") must not have to appear in the transcript.
    stop = {
        "the", "and", "for", "you", "your", "our", "was", "were", "with",
        "yesterday", "today", "earlier", "previous", "interview", "project",
        "continue", "resume", "carry", "please", "from", "that", "this",
        "have", "has", "had", "want", "give", "take", "add", "more", "some",
        "thing", "things", "brd", "document", "conversation", "session",
        "same", "product", "name", "about", "what", "which", "when", "then",
        "back", "again", "rest", "left", "remaining",
    }
    needle = [
        t for t in q.lower().replace("-", " ").split()
        if len(t) > 2 and t not in stop
    ]
    scanned, errs = [], []
    for conv in completed:
        if len(scanned) >= limit:
            break
        try:
            turns = fetch_conversation(conv["id"])
        except Exception as exc:
            errs.append(f"{conv['id']}: {exc}")
            log(f"load_previous_interview: fetch failed {conv['id']}: {exc}")
            continue
        scanned.append((conv, turns))
        if not needle:
            continue
        blob = transcript_to_text(turns).lower()
        if all(t in blob for t in needle):
            log(f"load_previous_interview: matched {conv['id']} on {q!r}")
            res = _previous_result(conv["id"], turns, matched_on=q)
            log(f"load_previous_interview EXIT in {time.monotonic() - t0:.1f}s")
            return res

    # No text match — if only one interview exists, that is almost certainly it.
    if len(scanned) == 1:
        conv, turns = scanned[0]
        log(f"load_previous_interview: sole completed interview {conv['id']}")
        res = _previous_result(conv["id"], turns, matched_on="only completed interview")
        log(f"load_previous_interview EXIT in {time.monotonic() - t0:.1f}s")
        return res

    log(f"load_previous_interview: no match for {q!r} ({len(scanned)} scanned)")
    return {
        "ok": True,
        "matched": False,
        "message": (
            f"No stored interview matched {q!r}. Ask the stakeholder which project "
            "they mean, or pass their answer back as conversation_id. "
            "Never invent a previous interview."
        ),
        "query": q,
        "candidates": [
            {
                "conversation_id": c["id"],
                "created_at": c.get("created_at"),
                "excerpt": transcript_to_text(t)[:200].replace("\n", " "),
            }
            for c, t in scanned
        ],
        "errors": errs[:3],
    }


def _previous_result(cid: str, turns: list[dict], matched_on: str) -> dict:
    text = transcript_to_text(turns)
    if not text.strip():
        return {"ok": False, "matched": False, "error": f"Conversation {cid} has no transcript text."}
    result = {
        "ok": True,
        "matched": True,
        "matched_on": matched_on,
        "conversation_id": cid,
        "created_at": (turns[0] or {}).get("created_at"),
        "turns": len(turns),
        "transcript_text": text,
        "note": (
            "This is the earlier interview. Do not re-ask what it already covers. "
            "To generate later, pass this transcript_text (plus anything added now) "
            "to generate_brd."
        ),
    }
    log(
        f"load_previous_interview -> {cid}: {len(turns)} turns, "
        f"text={len(text)} chars, payload={len(json.dumps(result))} chars"
    )
    return result


@mcp.tool()
def get_brd_result(job_id: str, wait_seconds: int = 20) -> dict:
    """Collect the result of a BRD generation job started by generate_brd.

    Waits up to wait_seconds (max 25) for the job to finish, then returns the
    final result with the download link, or {"status": "running", ...} if it
    needs more time — in that case call this tool again with the same job_id.
    """
    job = _JOBS.get((job_id or "").strip())
    if job is None:
        return {
            "ok": False,
            "error": f"Unknown job_id '{job_id}'. Call generate_brd again.",
        }
    waited = _wait_for_job(job_id, max(1, min(int(wait_seconds or 20), 25)))
    if waited:
        return job["result"]
    elapsed = int(time.time() - job["started"])
    log(f"job {job_id} still running after {elapsed}s")
    return {
        "ok": True,
        "status": "running",
        "job_id": job_id,
        "elapsed_seconds": elapsed,
        "message": "Still generating. Call get_brd_result with this job_id "
        "again — do not report failure while status is running.",
    }


# ---------------------------------------------------------------------------
# Background job plumbing — keeps every tool call well under Foundry's ~30s
# MCP timeout while the full pipeline takes ~110s (gpt-5-1 structuring).
# ---------------------------------------------------------------------------

_JOBS: dict[str, dict] = {}


def _wait_for_job(job_id: str, seconds: float) -> bool:
    """Block until the job leaves 'running' (or the budget expires)."""
    job = _JOBS[job_id]
    deadline = time.time() + seconds
    while time.time() < deadline:
        if job["status"] != "running":
            return True
        time.sleep(0.4)
    return job["status"] != "running"


def _run_job(job_id: str, cid: str, transcript_text: str = "") -> None:
    job = _JOBS[job_id]
    try:
        job["result"] = _generate_brd_blocking(cid, transcript_text)
        job["status"] = "done" if job["result"].get("ok") else "failed"
    except Exception as exc:  # never let a job die silently
        job["status"] = "failed"
        job["result"] = {
            "ok": False,
            "error": f"{type(exc).__name__}: {exc}",
            "job_id": job_id,
        }
        log(f"job {job_id} FAILED: {type(exc).__name__}: {exc}")
        return
    log(
        f"job {job_id} {job['status']} after {int(time.time() - job['started'])}s "
        f"-> {job['result'].get('download_url') or job['result'].get('error')}"
    )


def _turns_from_text(text: str) -> list[dict]:
    """Parse an agent-supplied inline transcript into pipeline turns.

    Accepts the canonical "SPEAKER: content" line format (what
    `transcript_to_text` produces) and falls back to treating the whole block
    as a single stakeholder utterance if no speaker labels are present.
    """
    turns: list[dict] = []
    speaker_alias = {
        "stakeholder": "STAKEHOLDER",
        "user": "STAKEHOLDER",
        "participant": "STAKEHOLDER",
        "ai_agent": "AI_AGENT",
        "agent": "AI_AGENT",
        "assistant": "AI_AGENT",
        "ai": "AI_AGENT",
    }
    current: dict | None = None
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line.strip():
            continue
        head, sep, rest = line.partition(":")
        speaker = speaker_alias.get(head.strip().lower()) if sep else None
        if speaker:
            if current:
                turns.append(current)
            current = {"speaker": speaker, "content": rest.strip(), "created_at": None}
        elif current is not None:
            current["content"] += "\n" + line.strip()
    if current:
        turns.append(current)

    if not turns:  # no labels at all — keep the content rather than drop it
        turns = [{"speaker": "STAKEHOLDER", "content": text.strip(), "created_at": None}]
    return [t for t in turns if t["content"].strip()]


def _generate_brd_blocking(cid: str, transcript_text: str = "") -> dict:
    """The original synchronous pipeline (runs inside a job thread).

    Two sources, in priority order:
      1. `transcript_text` — passed inline by the agent. Used for SAME-SESSION
         generation: an in-progress conversation cannot be fetched from
         Foundry yet (verified 22 Dec 2026 — status IN_PROGRESS, no items).
      2. `cid` / most recent completed conversation — the original path.
    """
    if transcript_text.strip():
        # Inline transcript supplied by the agent — no server round-trip.
        turns = _turns_from_text(transcript_text)
        cid = cid or "inline-session"
        log(f"inline transcript accepted ({len(turns)} turns)")
    elif not cid:
        # Pick the conversation: explicit id, else most recent completed one.
        candidates = list_conversations(limit=10)
        errors = []
        for conv in candidates:
            if "COMPLETED" not in str(conv.get("status", "")).upper():
                continue
            try:
                turns = fetch_conversation(conv["id"])
                cid = conv["id"]
                break
            except Exception as exc:  # stored but empty / not readable yet
                errors.append(f"{conv['id']}: {exc}")
        if not cid:
            log("generate FAILED: no completed conversation with transcript")
            return {
                "ok": False,
                "error": "No completed conversation with transcript text found yet. "
                "End the voice session first, wait a few seconds, and retry.",
                "seen": candidates,
                "detail": errors[:3],
            }
    else:
        turns = fetch_conversation(cid)  # raises a helpful message if unknown

    transcript = transcript_to_text(turns)
    if not transcript.strip():
        log(f"generate FAILED: {cid} has no transcript text")
        return {"ok": False, "error": f"Conversation {cid} has no transcript text."}

    session_date = (turns[0] or {}).get("created_at") if turns else None

    # Structure (gpt-5-1) + schema validation + Word generation
    brd = structure_transcript(
        transcript, discussion_id=cid, session_date=session_date
    )
    project = (brd.get("project") or {}).get("project_name") or "Untitled_Project"
    save_brd(brd, project)

    safe_project = "".join(c if c.isalnum() or c in "-_" else "_" for c in project)
    docx_path = generate_docx(brd, f"BRD_{safe_project}")

    # Publish under an unguessable token path (served by this process)
    token = secrets.token_urlsafe(16)
    dest_dir = DOWNLOAD_DIR / token
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / Path(docx_path).name
    shutil.copy2(docx_path, dest)
    expires = datetime.now(timezone.utc) + timedelta(days=7)

    statuses = {}
    for item in brd.get("requirements") or []:
        st = item.get("status") or "unknown"
        statuses[st] = statuses.get(st, 0) + 1

    url = f"{PUBLIC_BASE_URL}/files/{token}/{dest.name}"
    log(f"generate -> OK conv={cid} project={project!r} url={url}")
    return {
        "ok": True,
        "conversation_id": cid,
        "project_name": project,
        "download_url": url,
        # The stakeholder clicks THIS in the chat. It is deliberately NOT part
        # of anything the agent says — prompt rule 6 forbids speaking the URL.
        "download_link": f"[Download the BRD]({url})",
        "delivery": (
            "Hand this link to the stakeholder in the chat only. "
            "Announce readiness in one short sentence and never read the URL aloud."
        ),
        "turns": len(turns),
        "requirement_statuses": statuses,
        "note": "Draft document — statuses remain Pending Confirmation until "
        "the Steering Committee approves. Do not present it as approved.",
        "expires": expires.isoformat(),
    }


# ---------------------------------------------------------------------------
# HTTP plumbing: key auth for /mcp, file serving for /files
# ---------------------------------------------------------------------------

_KEY_HEADERS = ("x-api-key", "api-key", "x-auth-token", "x-authorization")


def _authorised(request: Request) -> bool:
    if not API_KEY:  # fail closed — never run open
        return False
    for name in _KEY_HEADERS:
        if request.headers.get(name, "") == API_KEY:
            return True
    auth = request.headers.get("authorization", "")
    if auth in (f"Bearer {API_KEY}", f"ApiKey {API_KEY}"):
        return True
    return False


async def _mcp_auth_middleware(request, call_next):
    if request.url.path.startswith("/mcp"):
        if not _authorised(request):
            host = request.client.host if request.client else "?"
            log(f"401 /mcp {request.method} from {host} (missing/bad key)")
            return JSONResponse({"error": "unauthorised"}, status_code=401)
        response = await call_next(request)
        host = request.client.host if request.client else "?"
        log(f"/mcp {request.method} from {host} -> {response.status_code}")
        return response
    return await call_next(request)


async def _serve_file(request: Request) -> FileResponse:
    token = request.path_params["token"]
    name = request.path_params["name"]
    # token + name are constrained — no path traversal possible
    if not all(c.isalnum() or c in "-_" for c in token) or not all(
        c.isalnum() or c in "-_." for c in name
    ):
        return JSONResponse({"error": "not found"}, status_code=404)
    path = DOWNLOAD_DIR / token / name
    if not path.is_file():
        return JSONResponse({"error": "not found or expired"}, status_code=404)
    log(f"download {name} ({path.stat().st_size} bytes)")
    media_type = (
        "application/javascript"
        if name.endswith(".js")
        else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
    response = FileResponse(path, media_type=media_type)
    # The download links are opened from the Foundry origin (ai.azure.com);
    # without this the browser blocks the fetch as a cross-origin request.
    response.headers["Access-Control-Allow-Origin"] = "*"
    return response


from starlette.middleware.base import BaseHTTPMiddleware

mcp_app = mcp.streamable_http_app()
mcp_app.add_middleware(BaseHTTPMiddleware, dispatch=_mcp_auth_middleware)
mcp_app.router.routes.insert(0, Route("/files/{token}/{name}", _serve_file))

app = mcp_app  # uvicorn entry point


if __name__ == "__main__":
    import uvicorn

    if not API_KEY:
        sys.exit("MCP_API_KEY is required (fail closed). Set it and restart.")
    print(f"BRD MCP server on :8000   public base: {PUBLIC_BASE_URL}")
    print(f"  MCP endpoint : {PUBLIC_BASE_URL}/mcp   (key required)")
    print(f"  Files        : {PUBLIC_BASE_URL}/files/<token>/BRD_*.docx")
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")
