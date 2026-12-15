"""Step 2 — Structure a transcript into BRD JSON using gpt-4o-1.

WORKING (pending schema finalisation): calls the real Foundry endpoint with
DefaultAzureCredential auth. Replace brd_schema.json with Jithin's final
contract and update STRUCTURE_PROMPT — no other changes needed.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from openai import OpenAI

from config import CHAT_DEPLOYMENT, FOUNDRY_ENDPOINT, SCHEMA_PATH, TOKEN_SCOPE

STRUCTURE_PROMPT = """\
You are the requirements-structuring engine of an autonomous Business Analyst Agent.
Convert the Discussion transcript below into a BRD JSON object that validates
against the provided JSON schema.

Rules:
- project_name must never be null. Derive it from the conversation (e.g. the
  stated objective); if the discussion never names a project, use a short
  descriptive name based on the objective (e.g. "Production Planning Dashboard").
- generated_at and every traceability date MUST be today's date: {today}.
  discussion_id MUST be exactly: {discussion_id}. Never invent other dates or IDs.
- Never invent missing values. Use null, empty arrays, or status PENDING_CLARIFICATION.
- Sections must summarise ONLY what was actually discussed. If a topic never
  came up, leave it null/empty — do not fabricate. An executive_summary may be
  written from the facts that WERE confirmed.
- Classify requirement types honestly: dates, deadlines, milestones and budget
  limits are CONSTRAINT — not FUNCTIONAL. Actual features/capabilities are
  FUNCTIONAL; quality attributes (performance, security) are NON_FUNCTIONAL.
- Status rules: APPROVED only when the Decision Maker explicitly said they
  approve/accept the requirement in the transcript. A confirmed fact or date
  given by a stakeholder is CONFIRMED, not APPROVED.
- Preserve traceability: every requirement and traceability entry must reference
  the stakeholder who stated it.
- Gaps and conflicts go into gaps_and_conflicts, not into requirements.
- Output ONLY the JSON object, no prose, no markdown fences.
"""


def get_client() -> OpenAI:
    """Authenticated OpenAI client bound to the Foundry endpoint."""
    token_provider = get_bearer_token_provider(DefaultAzureCredential(), TOKEN_SCOPE)
    return OpenAI(base_url=FOUNDRY_ENDPOINT, api_key=token_provider)


def structure_transcript(
    transcript_text: str,
    client: OpenAI | None = None,
    discussion_id: str | None = None,
) -> dict:
    """Run gpt-4o-1 over the transcript and return validated BRD JSON."""
    client = client or get_client()
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))

    today = date.today().isoformat()
    prompt = STRUCTURE_PROMPT.format(
        today=today, discussion_id=discussion_id or "local-session"
    )

    response = client.responses.create(
        model=CHAT_DEPLOYMENT,
        instructions=prompt,
        input=(
            f"JSON Schema:\n{json.dumps(schema)}\n\n"
            f"Discussion transcript:\n{transcript_text}\n\n"
            "Return the BRD JSON object now."
        ),
    )
    raw = response.output_text.strip()
    # Defensive: strip markdown fences if the model adds them anyway
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    brd = json.loads(raw)
    # Model sometimes returns null project_name — derive a fallback instead of failing
    if not (brd.get("project_name") or "").strip():
        participant = (brd.get("participant") or {}).get("name") or "Project"
        brd["project_name"] = f"BRD_{participant}"

    # Force-correct machine fields — never trust the model for dates/IDs
    brd["generated_at"] = f"{today}T00:00:00Z"
    for row in brd.get("traceability") or []:
        row["date"] = today
        row["discussion_id"] = discussion_id or "local-session"

    validate_minimal(brd)
    return brd


def validate_minimal(brd: dict) -> None:
    """Fast sanity check before handing off to document generation."""
    missing = [k for k in ("project_name", "sections", "requirements") if not brd.get(k)]
    if "requirements" in missing:
        raise ValueError(
            "No requirements extracted from the transcript. Common causes:\n"
            "  - The discussion ended at the consent gate (agent requires explicit 'yes')\n"
            "  - The conversation was too short / no project details were shared\n"
            "  - Run live_session.py again, say YES to consent, then discuss a real project"
        )
    if missing:
        raise ValueError(f"BRD JSON missing/empty required keys: {missing}")


def save_brd(brd: dict, project_name: str | None) -> Path:
    from config import OUTPUT_DIR

    OUTPUT_DIR.mkdir(exist_ok=True)
    name = (project_name or "").strip() or "Untitled_Project"
    safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in name)
    path = OUTPUT_DIR / f"BRD_{safe}.json"
    path.write_text(json.dumps(brd, indent=2, ensure_ascii=False), encoding="utf-8")
    return path
