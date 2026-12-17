"""Schema-driven filler for BRD JSON v1.2.0.

The structuring LLM is asked for the full schema, but a strict schema
(additionalProperties:false + every key required) must never depend on the model
being perfect. This module normalises model output so it ALWAYS validates:

- missing required keys  -> filled with schema-safe defaults (null / [] / "")
- extra keys             -> pruned (additionalProperties:false)
- wrong-case enums       -> canonicalised ("FUNCTIONAL" -> "functional")
- invalid IDs            -> renumbered (REQ-001, US-001, GAP-001...) with all
                            cross-references remapped
- bad date formats       -> parsed or cleared to null
- derived fields         -> computed (traceability coverage, missing sections,
                            completeness status, document generation block)

Never invents content: unknown values become null/[]/"Not provided".
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
DATETIME_RE = re.compile(r"^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}")
DATE_FORMATS = ["%d %B %Y", "%d %b %Y", "%B %d, %Y", "%m/%d/%Y", "%d/%m/%Y", "%Y-%m-%d"]

ID_PREFIX = {
    "requirement": "REQ", "user_story": "US", "gap": "GAP", "mapping": "MAP",
    "stakeholder": "STK", "decision": "DEC", "dependency": "DEP", "risk": "RSK",
    "question": "QST", "conflict": "CFL", "approval": "APR", "metric": "MET",
    "constraint": "CON", "assumption": "ASM", "discussion": "DSN", "project": "PRJ",
}

# Preferred fallback when an enum value is missing/invalid (first match wins).
ENUM_PREFERENCE = [
    "pending_confirmation", "pending_clarification", "open", "identified",
    "not_provided", "incomplete", "unresolved", "captured", "not_requested",
    "not_submitted", "proposed", "draft",
]

EXPLICIT_ENUM_DEFAULTS = {
    "project_status": "not_provided",
    "approval_status": "not_submitted",
    "completeness_status": "incomplete",
    "generation_status": "not_requested",
    "processing_status": "captured",
    "resolution_status": "unresolved",
    "discussion_type": "individual_voice",
    "source_type": "stakeholder_statement",
    "approval_authority": "not_established",   # never infer authority
    "approval_scope": "requirements",
    "dependency_type": "other",
    "gap_type": "other",
    "category": "other",
    "severity": "medium",
}

ROLE_HINTS = [
    ("sponsor", "project_sponsor_owner"), ("owner", "project_sponsor_owner"),
    ("end user", "end_user"), ("end-user", "end_user"),
    ("sme", "subject_matter_expert"), ("subject matter", "subject_matter_expert"),
    ("project manager", "project_manager"), ("manager", "project_manager"),
]


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _resolve(node: Any, root: dict) -> Any:
    while isinstance(node, dict) and "$ref" in node:
        pointer = node["$ref"]
        cur: Any = root
        for part in pointer.lstrip("#/").split("/"):
            cur = cur[part]
        node = cur
    return node


def _new_id(ctx: dict, key: str) -> str:
    base = key[:-3] if key.endswith("_id") else key
    prefix = ID_PREFIX.get(base) or re.sub(r"[^A-Z]", "", base[:4].upper()) or "ID"
    ctx["counts"][prefix] = ctx.get("counts", {}).get(prefix, 0) + 1
    return f"{prefix}-{ctx['counts'][prefix]:03d}"


def _canon(value: str, values: list) -> str | None:
    lv = value.lower().strip()
    for v in values:
        if isinstance(v, str) and v.lower() == lv:
            return v
    # prefix match: "Functional Requirements" -> "functional", "high priority" -> "High"
    if len(lv) >= 4:
        for v in values:
            if isinstance(v, str) and (lv.startswith(v.lower()) or v.lower().startswith(lv)):
                return v
    return None


def _enum_default(key: str | None, values: list) -> Any:
    explicit = EXPLICIT_ENUM_DEFAULTS.get(key or "")
    if explicit is not None and explicit in values:
        return explicit
    if key == "roles":
        return "other"  # caller applies role hints before reaching here
    for pref in ENUM_PREFERENCE:
        if pref in values:
            return pref
    if None in values:
        return None
    for v in values:
        if isinstance(v, str):
            return v
    return values[0] if values else None


def _fix_format(value: str, fmt: str) -> str | None:
    if fmt == "date":
        if DATE_RE.match(value):
            return value
        for f in DATE_FORMATS:
            try:
                return datetime.strptime(value.strip(), f).date().isoformat()
            except ValueError:
                continue
        return None
    if fmt == "date-time":
        if DATETIME_RE.match(value):
            return value.replace(" ", "T")
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).isoformat()
        except ValueError:
            return None
    return value


def _role_default(value: Any) -> Any:
    if isinstance(value, str):
        lv = value.lower()
        for hint, mapped in ROLE_HINTS:
            if hint in lv:
                return mapped
    return "other"


def walk(schema: Any, value: Any, key: str | None, ctx: dict, root: dict) -> Any:
    schema = _resolve(schema, root)
    if not isinstance(schema, dict):
        return value

    if "const" in schema:
        return schema["const"]

    if "enum" in schema:
        values = schema["enum"]
        if value in values:
            return value
        if isinstance(value, str):
            if key == "roles":
                return _role_default(value)
            c = _canon(value, values)
            if c is not None:
                return c
        return _enum_default(key, values)

    t = schema.get("type")
    types = t if isinstance(t, list) else [t]

    if "object" in types:
        if not isinstance(value, dict):
            value = {}
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            value = {k: v for k, v in value.items() if k in props}
        for req_key in schema.get("required", []):
            value[req_key] = walk(props.get(req_key, {}), value.get(req_key), req_key, ctx, root)
        for k in list(value):
            if k in props and k not in schema.get("required", []):
                value[k] = walk(props[k], value[k], k, ctx, root)
        return value

    if "array" in types:
        if value is None:
            return []
        if not isinstance(value, list):
            value = [value]
        item_schema = schema.get("items", {})
        out = [walk(item_schema, v, key, ctx, root) for v in value]
        # uniqueItems safety
        try:
            seen, dedup = set(), []
            for v in out:
                marker = v if not isinstance(v, (dict, list)) else id(v)
                if marker in seen and isinstance(v, (str, int, float, bool)) is False:
                    continue
                if isinstance(v, (str, int, float, bool)) and v in seen:
                    continue
                seen.add(marker)
                dedup.append(v)
            out = dedup
        except Exception:
            pass
        return out

    if "string" in types:
        fmt = schema.get("format")
        if value is None:
            if "null" in types:
                return None
            if key and key.endswith("_id") and not schema.get("pattern"):
                return _new_id(ctx, key)
            if schema.get("minLength", 0) > 0:
                return "Not provided"
            return ""
        if not isinstance(value, str):
            value = str(value)
        if fmt:
            fixed = _fix_format(value, fmt)
            if fixed is None:
                return None if "null" in types else "Not provided"
            value = fixed
        pattern = schema.get("pattern")
        if pattern and not re.fullmatch(pattern, value):
            if key and key.endswith("_id"):
                return _new_id(ctx, key)
            return None if "null" in types else "Not provided"
        if len(value) < schema.get("minLength", 0):
            return "Not provided"
        return value

    if "integer" in types or "number" in types:
        if value is None:
            return None if "null" in types else 0
        return value

    if "boolean" in types:
        if value is None:
            return False
        return bool(value)

    if "null" in types:
        return value
    return value


# ------------------------------------------------------------------ ID fixes

def _renumber(items: list, id_key: str, prefix: str) -> dict:
    """Force sequential IDs; return old -> new map."""
    mapping: dict[str, str] = {}
    for i, item in enumerate(items, 1):
        old = item.get(id_key)
        new = f"{prefix}-{i:03d}"
        item[id_key] = new
        if old and old != new:
            mapping[old] = new
    return mapping


def _remap(lst: Any, mapping: dict) -> Any:
    if not isinstance(lst, list) or not mapping:
        return lst
    return list(dict.fromkeys(mapping.get(x, x) if isinstance(x, str) else x for x in lst))


def _fix_ids(data: dict) -> None:
    reqs = data.get("requirements") or []
    req_map = _renumber(reqs, "requirement_id", "REQ")

    stories = data.get("user_stories") or []
    stories = [s for s in stories if isinstance(s, dict)]
    us_map = _renumber(stories, "user_story_id", "US")

    for s in stories:
        s["related_requirement_ids"] = _remap(s.get("related_requirement_ids"), req_map)
    # A story with no requirement link cannot be justified — drop it (no fabrication)
    data["user_stories"] = [s for s in stories if s.get("related_requirement_ids")]

    gaps = data.get("gaps") or []
    gap_map = _renumber(gaps, "gap_id", "GAP")

    # Nullable IDs: number them when the model left them null
    for coll, id_key, prefix in (
        (data.get("constraints_assumptions", {}).get("constraints") or [], "constraint_id", "CON"),
        (data.get("constraints_assumptions", {}).get("assumptions") or [], "assumption_id", "ASM"),
        (data.get("success_metrics") or [], "metric_id", "MET"),
    ):
        for i, item in enumerate(coll, 1):
            if isinstance(item, dict) and not item.get(id_key):
                item[id_key] = f"{prefix}-{i:03d}"

    trace = data.get("traceability") or {}
    for m in trace.get("mappings") or []:
        if isinstance(m, dict):
            m["requirement_id"] = req_map.get(m.get("requirement_id"), m.get("requirement_id"))
            m["related_user_story_ids"] = _remap(m.get("related_user_story_ids"), us_map)
            m["related_gap_ids"] = _remap(m.get("related_gap_ids"), gap_map)

    # Prune references to stories/gaps that no longer exist
    valid_stories = {s["user_story_id"] for s in data["user_stories"]}
    valid_gaps = {g["gap_id"] for g in data.get("gaps") or []}
    for r in reqs:
        r["related_user_story_ids"] = [
            x for x in r.get("related_user_story_ids") or [] if x in valid_stories
        ]
    for m in trace.get("mappings") or []:
        if isinstance(m, dict):
            m["related_user_story_ids"] = [
                x for x in m.get("related_user_story_ids") or [] if x in valid_stories
            ]
            m["related_gap_ids"] = [
                x for x in m.get("related_gap_ids") or [] if x in valid_gaps
            ]

    for coll, field in (
        (data.get("gaps") or [], "related_requirement_ids"),
        (data.get("open_questions") or [], "related_requirement_ids"),
        (data.get("conflicts") or [], "affected_requirement_ids"),
        (data.get("dependencies") or [], "related_requirement_ids"),
    ):
        for item in coll:
            if isinstance(item, dict):
                item[field] = _remap(item.get(field), req_map)

    # Every requirement needs a traceability mapping
    mappings = trace.setdefault("mappings", [])
    have = {m.get("requirement_id") for m in mappings if isinstance(m, dict)}
    for r in reqs:
        if r["requirement_id"] not in have:
            mappings.append({
                "mapping_id": f"MAP-{r['requirement_id']}",
                "requirement_id": r["requirement_id"],
                "source_references": r.get("source_references", []) or [],
                "related_gap_ids": [],
                "related_user_story_ids": r.get("related_user_story_ids", []) or [],
                "related_decision_ids": [],
                "verification_method": None,
                "notes": [],
            })
    # remove mappings pointing at requirements that no longer exist
    valid_reqs = {r["requirement_id"] for r in reqs}
    trace["mappings"] = [
        m for m in mappings
        if isinstance(m, dict) and m.get("requirement_id") in valid_reqs
    ]


# ------------------------------------------------------------ derived fields

def _coverage(data: dict) -> None:
    reqs = data.get("requirements") or []
    trace = data.setdefault("traceability", {})
    with_src = sum(
        1 for r in reqs
        if r.get("source_stakeholder_ids") or r.get("source_references")
    )
    with_ac = sum(1 for r in reqs if r.get("acceptance_criteria"))
    trace["coverage_summary"] = {
        "requirements_with_sources": with_src,
        "requirements_without_sources": len(reqs) - with_src,
        "requirements_with_acceptance_criteria": with_ac,
        "requirements_without_acceptance_criteria": len(reqs) - with_ac,
    }


def _refine_statuses(data: dict) -> None:
    """fieldStatus must reflect whether content actually exists."""
    summary = data.get("executive_summary")
    if isinstance(summary, dict) and not summary.get("content"):
        summary["status"] = "not_provided"

    obj = data.get("main_project_objective")
    if isinstance(obj, dict) and not obj.get("description"):
        obj["status"] = "not_provided"

    scope = data.get("project_scope")
    if isinstance(scope, dict) and not (
        scope.get("scope_summary") or scope.get("in_scope") or scope.get("out_of_scope")
    ):
        scope["status"] = "not_provided"

    cf = data.get("current_future_state")
    if isinstance(cf, dict):
        for state_key in ("current_state", "future_state"):
            st = cf.get(state_key)
            if isinstance(st, dict) and not (st.get("description") or st.get("steps")):
                st["status"] = "not_provided"


def _missing_sections(data: dict) -> list:
    missing = []
    checks = [
        ("Executive Summary", (data.get("executive_summary") or {}).get("content")),
        ("Main Project Objective", (data.get("main_project_objective") or {}).get("description")),
        ("Project Scope", data.get("project_scope") or {}),
        ("Requirements", data.get("requirements")),
        ("Key Stakeholders", data.get("key_stakeholders")),
        ("Current vs Future State", data.get("current_future_state") or {}),
        ("Constraints and Assumptions", data.get("constraints_assumptions") or {}),
        ("Success Metrics", data.get("success_metrics")),
    ]

    def empty(v):
        if isinstance(v, dict):
            # scope: any of summary/in/out counts; state: description or steps
            if "scope_summary" in v:
                return not (v.get("scope_summary") or v.get("in_scope") or v.get("out_of_scope"))
            if "current_state" in v:  # current_future_state block
                return empty(v.get("current_state")) and empty(v.get("future_state"))
            if "description" in v and "steps" in v:  # processState
                return not (v.get("description") or v.get("steps"))
            if "constraints" in v:  # constraints_assumptions
                return not (v.get("constraints") or v.get("assumptions"))
            return not v
        if isinstance(v, list):
            return not v
        return v in (None, "")

    for name, value in checks:
        if empty(value):
            missing.append(name)
    return missing


def fill_defaults(data: dict, schema: dict) -> dict:
    """Normalise model output so it validates against the v1.2.0 schema."""
    ctx: dict = {"counts": {}}
    out = walk(schema, data, None, ctx, schema)
    if not isinstance(out, dict):
        raise ValueError("BRD JSON must be an object.")

    out["schema_version"] = "1.2.0"

    # project_name must never be null (model rule + code fallback)
    project = out.setdefault("project", {})
    if not (project.get("project_name") or "").strip():
        objective = (out.get("main_project_objective") or {}).get("description")
        owner = project.get("project_owner")
        if objective:
            project["project_name"] = objective.strip().rstrip(".")[:80]
        elif owner:
            project["project_name"] = f"Project — {owner}"
        else:
            project["project_name"] = "Untitled Project"

    _fix_ids(out)
    _coverage(out)
    _refine_statuses(out)

    # project timestamps
    project = out.setdefault("project", {})
    now = _now_iso()
    project.setdefault("created_at", now)
    project.setdefault("last_updated_at", now)
    project["last_updated_at"] = now

    # validation block
    missing = _missing_sections(out)
    validation = out.setdefault("validation", {})
    validation["missing_sections"] = missing
    validation["completeness_status"] = "incomplete" if missing else "ready_for_stakeholder_review"
    validation.setdefault("quality_checks", [])
    validation.setdefault("review_notes", [])
    validation["last_reviewed_at"] = now

    # document generation block
    dg = out.setdefault("document_generation", {})
    dg.setdefault("requested", True)
    dg["template_name"] = dg.get("template_name") or "iConnect_BRD_Template"
    dg["generation_status"] = "ready"
    dg["generated_at"] = now
    dg.setdefault("generation_notes", [])

    return out


def record_schema_check(data: dict, passed: bool, details: str) -> None:
    """Append the schema-validation quality check after validation ran."""
    validation = data.setdefault("validation", {})
    checks = validation.setdefault("quality_checks", [])
    checks[:] = [c for c in checks if c.get("check_name") != "schema_validation_brd_v1_2_0"]
    checks.append({
        "check_name": "schema_validation_brd_v1_2_0",
        "status": "passed" if passed else "failed",
        "details": details,
    })
