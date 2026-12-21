"""Step 2 — Structure a transcript into BRD JSON (schema v1.2.0) using gpt-5-1.

Pipeline: transcript -> gpt-5-1 -> schema_fill normalisation -> jsonschema
validation -> validated BRD JSON ready for generate_brd.py (Jithin's generator).

Machine-owned fields (dates, discussion_id, coverage, completeness) are computed
in code — never trusted from the model.
"""

from __future__ import annotations

import json
import re
import time
from datetime import date
from pathlib import Path

from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from openai import OpenAI

from config import CHAT_DEPLOYMENT, FOUNDRY_ENDPOINT, SCHEMA_PATH, TOKEN_SCOPE
from schema_fill import fill_defaults, record_schema_check

STRUCTURE_PROMPT = """\
You are the requirements-structuring engine of an autonomous Business Analyst Agent.
Convert the Discussion transcript below into a BRD JSON object that validates
against the provided JSON Schema (Voice-Integrated-BA-Agent BRD Schema v1.2.0).

TOP-LEVEL STRUCTURE - all 21 keys are required, always present:
schema_version, project, executive_summary, main_project_objective, project_scope,
requirements, key_stakeholders, current_future_state, constraints_assumptions,
success_metrics, traceability, gaps, user_stories, discussions, decisions,
dependencies, risks, open_questions, conflicts, validation, approvals,
document_generation.

HARD RULES
1. Output ONLY the JSON object. No prose, no markdown fences, no comments.
2. schema_version must be exactly "1.2.0".
3. Today's date is {today}. Dates use YYYY-MM-DD, timestamps use ISO-8601.
   discussion_id must be exactly "{discussion_id}". Never invent other dates or IDs.
4. Identifier formats: requirements REQ-001, REQ-002...; user stories US-001...;
   gaps GAP-001...; traceability mapping_id MAP-<requirement_id>. Number from 001.
5. NO FABRICATION. If a topic was never discussed: strings -> null, arrays -> [],
   field status -> "not_provided". Never invent stakeholders, metrics, dates,
   quotes or business rules.
6. fieldStatus vocabulary: provided | confirmed | pending_confirmation |
   not_provided | unclear | conflicting | not_applicable.
   "confirmed" only when the stakeholder explicitly stated the fact in this
   transcript; "not_provided" when the topic never came up.
7. requirement.status: draft | pending_clarification | confirmed | approved |
   rejected | deferred. Use "confirmed" for clearly stated requirements.
   Use "approved" ONLY when the Decision Maker explicitly approved that exact
   requirement in the transcript. approval_status stays "not_submitted" unless
   there is explicit approval evidence.
8. requirement.category (lowercase): functional | non_functional | business |
   reporting | data | integration | security | compliance | usability |
   performance | availability | accessibility | other.
   Solution capabilities are functional/non_functional. Deadlines, budget caps
   and governance rules belong in constraints_assumptions.constraints (category
   timeline/budget/regulatory...) and as requirements only if they constrain the
   solution behaviour.
9. priority values (exact casing, or null): Must Have | Should Have | Could Have |
   Won't Have | Critical | High | Medium | Low.
10. stakeholder.roles values (exact): project_sponsor_owner | end_user |
    subject_matter_expert | project_manager | other.
    Map: Sponsor/Owner -> project_sponsor_owner; SME -> subject_matter_expert;
    Project Manager -> project_manager; End User -> end_user; else other.
    approval_authority: "confirmed_authority" ONLY when the person explicitly
    stated they hold approval authority; never infer it from a job title.
    approval_authority_basis must quote/paraphrase that evidence, else null.
11. approvals: empty array unless someone explicitly approved something in the
    transcript. decisions: only decisions actually stated.
12. user_stories: only stories directly supported by the transcript. Each story
    needs related_requirement_ids with at least one existing REQ id. If unsure,
    output an empty array.
13. traceability.mappings: one mapping per requirement, mapping_id
    "MAP-<requirement_id>", source_references pointing at the stakeholder who
    stated it (source_type "stakeholder_statement").
14. discussions: exactly one entry - discussion_id "{discussion_id}",
    discussion_type "individual_voice", processing_status "analysed", consent
    block reflecting what the transcript actually shows (consent_obtained true
    only if the stakeholder explicitly gave consent).
15. validation: leave completeness_status "incomplete" and missing_sections to
    be computed, quality_checks empty array.
16. document_generation: generation_status "ready",
    template_name "iConnect_BRD_Template", requested true.
17. Fill EVERY required key. Prefer null and empty arrays over omitting a key.
    Never output a key that is not in the schema (additionalProperties is false).
18. Every requirement carries source_stakeholder_ids (the stakeholder ids from
    this transcript) and at least one source_reference.
19. project.project_name must never be null: use the name stated in the
    transcript, else derive a short descriptive name from the objective, else
    the participant's name.
20. PRESERVE EVERY EXPLICIT DATE. A stated target/completion date goes in
    project.target_completion_date; every other stated deadline or milestone
    (sign-off, build, testing, go-live) becomes its own timeline constraint with
    the exact date. Never drop a date the stakeholder said out loud.
"""


def get_client() -> OpenAI:
    """Authenticated OpenAI client bound to the Foundry endpoint."""
    provider = get_bearer_token_provider(DefaultAzureCredential(), TOKEN_SCOPE)

    def _provider_with_retry(*_args, **_kwargs) -> str:
        # The az CLI spawn can fail transiently under system load (AV/file-lock
        # contention on az.cmd) - retry hard so one bad spawn never kills a job.
        last_exc: Exception | None = None
        for attempt in range(4):
            try:
                return provider()
            except Exception as exc:  # noqa: BLE001 - any auth error is retryable here
                last_exc = exc
                time.sleep(1.5 * (attempt + 1))
        raise RuntimeError(
            f"token acquisition failed after 4 attempts: {last_exc}"
        ) from last_exc

    return OpenAI(base_url=FOUNDRY_ENDPOINT, api_key=_provider_with_retry)


def _strip_fences(raw: str) -> str:
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    return raw.strip()


def validate_with_schema(brd: dict, schema: dict) -> None:
    """Strict validation against brd_schema.json v1.2.0."""
    try:
        from jsonschema import Draft202012Validator, FormatChecker
    except ImportError as exc:
        raise RuntimeError(
            "Install jsonschema: .venv-live\\Scripts\\pip install jsonschema"
        ) from exc

    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = sorted(validator.iter_errors(brd), key=lambda e: list(e.absolute_path))
    if errors:
        preview = "\n".join(
            f"- {'.'.join(str(p) for p in err.absolute_path) or '<root>'}: {err.message}"
            for err in errors[:15]
        )
        extra = f"\n... and {len(errors) - 15} more" if len(errors) > 15 else ""
        raise ValueError(f"BRD JSON failed schema validation:\n{preview}{extra}")


def validate_content(brd: dict) -> None:
    """The transcript must have yielded SOME substance — otherwise fail honestly."""
    ca = brd.get("constraints_assumptions") or {}
    substance = [
        brd.get("requirements"),
        ca.get("constraints"),
        ca.get("assumptions"),
        brd.get("success_metrics"),
        brd.get("user_stories"),
        brd.get("gaps"),
        brd.get("open_questions"),
    ]
    if not any(substance):
        raise ValueError(
            "No requirements or constraints extracted from the transcript. Common causes:\n"
            "  - The discussion ended at the consent gate (agent requires explicit 'yes')\n"
            "  - The conversation was too short / no project details were shared\n"
            "  - Run live_session.py again, say YES to consent, then discuss a real project"
        )


def _inject_discussion(
    brd: dict,
    transcript_text: str,
    discussion_id: str | None,
    session_date: str | None = None,
) -> None:
    """Force the real conversation id + honest consent detection (code, not model)."""
    discussions = brd.get("discussions") or []
    if not discussions:
        discussions = [{
            "discussion_id": discussion_id or "local-session",
            "project_id": None,
            "participant_ids": [],
            "discussion_date": None,
            "discussion_type": "individual_voice",
            "consent": {
                "consent_obtained": False,
                "notice_version": None,
                "consent_timestamp": None,
                "recording_permitted": False,
                "transcription_permitted": False,
            },
            "summary": None,
            "transcript_reference": None,
            "language": "English",
            "processing_status": "analysed",
        }]
        brd["discussions"] = discussions

    consent_yes = bool(re.search(
        r"(yes[^.\n]{0,60}consent|i (do )?consent|consent[^.\n]{0,30}(given|confirmed|yes))",
        transcript_text, re.IGNORECASE,
    ))
    d = discussions[0]
    d["discussion_id"] = discussion_id or d.get("discussion_id") or "local-session"
    d["discussion_type"] = "individual_voice"
    d["processing_status"] = "analysed"
    if session_date:
        d["discussion_date"] = session_date  # real session timestamp from the transcript
    consent = d.setdefault("consent", {})
    consent["consent_obtained"] = consent_yes
    consent["recording_permitted"] = consent_yes
    consent["transcription_permitted"] = consent_yes


def structure_transcript(
    transcript_text: str,
    client: OpenAI | None = None,
    discussion_id: str | None = None,
    session_date: str | None = None,
) -> dict:
    """Run gpt-5-1 over the transcript and return validated BRD JSON (v1.2.0)."""
    client = client or get_client()
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))

    today = date.today().isoformat()
    prompt = STRUCTURE_PROMPT.format(
        today=today, discussion_id=discussion_id or "local-session"
    )

    # Timing print lands in mcp_server.log when run inside a job thread.
    _t0 = time.time()
    response = client.responses.create(
        model=CHAT_DEPLOYMENT,
        instructions=prompt,
        input=(
            f"JSON Schema (v1.2.0):\n{json.dumps(schema)}\n\n"
            f"Discussion transcript:\n{transcript_text}\n\n"
            "Return the BRD JSON object now."
        ),
        # gpt-5 reasoning effort: "low" keeps structuring fast (~30-90s) and
        # predictable. Default/medium effort let one call run 10+ minutes,
        # which blew past the suite's 300s link wait (S11, 21 Dec).
        reasoning={"effort": "low"},
    )
    print(f"[structure] {CHAT_DEPLOYMENT} call: {time.time() - _t0:.1f}s")
    raw = _strip_fences(response.output_text)

    try:
        brd = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Model did not return valid JSON: {exc}\nRaw output (first 500 chars): {raw[:500]}"
        ) from exc
    if not isinstance(brd, dict):
        raise ValueError("Model returned a non-object JSON value.")

    # Normalise against the strict schema (fills, prunes, renumbers, computes)
    brd = fill_defaults(brd, schema)

    # Force-correct machine fields — never trust the model
    brd["schema_version"] = "1.2.0"
    _inject_discussion(brd, transcript_text, discussion_id, session_date)

    # Strict validation, then record the check inside validation.quality_checks
    validate_with_schema(brd, schema)
    record_schema_check(
        brd, True,
        f"Validated against brd-schema v1.2.0 on {today} (jsonschema Draft 2020-12).",
    )
    validate_content(brd)
    return brd


def save_brd(brd: dict, project_name: str | None) -> Path:
    from config import OUTPUT_DIR

    OUTPUT_DIR.mkdir(exist_ok=True)
    name = (project_name or "").strip() or "Untitled_Project"
    safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in name)
    path = OUTPUT_DIR / f"BRD_{safe}.json"
    path.write_text(json.dumps(brd, indent=2, ensure_ascii=False), encoding="utf-8")
    return path
