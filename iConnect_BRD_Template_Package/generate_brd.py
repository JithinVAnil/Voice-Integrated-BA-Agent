#!/usr/bin/env python3
"""Generate a branded i-Connectresources BRD DOCX from BRD JSON.

Expected input: structured BRD JSON matching brd_schema.json (v1.2.0).
Dependencies: python-docx; jsonschema is optional but recommended for validation.

Example:
  python generate_brd.py --data BRD_Project.json \
      --template iConnect_BRD_Template.docx --output BRD_Project.docx \
      --schema brd_schema.json

Python API:
  from generate_brd import generate_brd
  generate_brd(data_path="BRD_Project.json",
               template_path="iConnect_BRD_Template.docx",
               output_path="BRD_Project.docx",
               schema_path="brd_schema.json")
"""
from __future__ import annotations
import argparse
import copy
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

NOT_PROVIDED = "Not provided"


def get_path(data: Dict[str, Any], dotted_path: str, default: Any = None) -> Any:
    value: Any = data
    for key in dotted_path.split("."):
        if not isinstance(value, dict) or key not in value:
            return default
        value = value[key]
    return default if value is None else value


def text(value: Any, default: str = NOT_PROVIDED) -> str:
    if value is None or value == "":
        return default
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, list):
        if not value:
            return default
        return "; ".join(text(v, "") for v in value if v is not None)
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, str):
        if re.fullmatch(r'[a-z0-9]+(?:_[a-z0-9]+)+', value):
            return value.replace('_', ' ').title()
        if value.isalpha() and value == value.lower():
            return value.title()
    return str(value)


def source_label(sources: Any) -> str:
    if not isinstance(sources, list) or not sources:
        return NOT_PROVIDED
    labels = []
    for src in sources:
        if not isinstance(src, dict):
            continue
        parts = [src.get("stakeholder_id"), src.get("discussion_id"), src.get("document_reference")]
        label = " / ".join(str(p) for p in parts if p)
        if label:
            labels.append(label)
    return "; ".join(labels) if labels else NOT_PROVIDED


def set_cell(cell, value: Any, font_size: float = 8.0, bold: bool = False) -> None:
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.space_before = Pt(0)
    run = p.add_run(text(value, ""))
    run.font.name = "Arial"
    run.font.size = Pt(font_size)
    run.font.color.rgb = RGBColor.from_string("243447")
    run.bold = bold


def shade_cell(cell, fill: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = tcPr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tcPr.append(shd)
    shd.set(qn("w:fill"), fill)


def dotted_join(items: Any, attr: str) -> str:
    if not isinstance(items, list) or not items:
        return NOT_PROVIDED
    values = [str(x.get(attr)) for x in items if isinstance(x, dict) and x.get(attr) not in (None, "")]
    return "; ".join(values) if values else NOT_PROVIDED


def build_replacements(data: Dict[str, Any]) -> Dict[str, str]:
    p = data.get("project", {}) or {}
    obj = data.get("main_project_objective", {}) or {}
    scope = data.get("project_scope", {}) or {}
    summary = data.get("executive_summary", {}) or {}
    cf = data.get("current_future_state", {}) or {}
    current = cf.get("current_state", {}) or {}
    future = cf.get("future_state", {}) or {}
    validation = data.get("validation", {}) or {}
    dg = data.get("document_generation", {}) or {}
    tc = (data.get("traceability", {}) or {}).get("coverage_summary", {}) or {}
    constraints_assumptions = data.get("constraints_assumptions", {}) or {}
    desired = obj.get("desired_outcomes", []) or []
    notes = dg.get("generation_notes", []) or []
    replacements = {
        "{{PROJECT_NAME}}": text(p.get("project_name")),
        "{{PROJECT_ID}}": text(p.get("project_id")),
        "{{ORGANISATION}}": text(p.get("organisation")),
        "{{BUSINESS_UNIT}}": text(p.get("business_unit")),
        "{{PROJECT_OWNER}}": text(p.get("project_owner")),
        "{{PROJECT_STATUS}}": text(p.get("project_status")),
        "{{START_DATE}}": text(p.get("start_date")),
        "{{TARGET_COMPLETION_DATE}}": text(p.get("target_completion_date")),
        "{{DOCUMENT_VERSION}}": text(data.get("schema_version"), "1.2.0"),
        "{{DOCUMENT_DATE}}": text(p.get("last_updated_at") or p.get("created_at")),
        "{{EXECUTIVE_SUMMARY}}": text(summary.get("content")),
        "{{OBJECTIVE_DESCRIPTION}}": text(obj.get("description")),
        "{{BUSINESS_PROBLEM}}": text(obj.get("business_problem")),
        "{{DESIRED_OUTCOMES}}": text(desired),
        "{{OBJECTIVE_BASELINE}}": text(obj.get("baseline")),
        "{{OBJECTIVE_TARGET}}": text(obj.get("target")),
        "{{OBJECTIVE_MEASUREMENT_PERIOD}}": text(obj.get("measurement_period")),
        "{{OBJECTIVE_TARGET_DATE}}": text(obj.get("target_date")),
        "{{OBJECTIVE_STATUS}}": text(obj.get("status")),
        "{{OBJECTIVE_SOURCES}}": source_label(obj.get("source_references")),
        "{{SCOPE_SUMMARY}}": text(scope.get("scope_summary")),
        "{{CURRENT_STATE_DESCRIPTION}}": text(current.get("description")),
        "{{FUTURE_STATE_DESCRIPTION}}": text(future.get("description")),
        "{{CHANGE_SUMMARY}}": text(cf.get("change_summary")),
        "{{VALIDATION_STATUS}}": text(validation.get("completeness_status")),
        "{{MISSING_SECTIONS}}": text(validation.get("missing_sections", [])),
        "{{REVIEW_NOTES}}": text(validation.get("review_notes", [])),
        "{{DOCUMENT_GENERATION_STATUS}}": text(dg.get("generation_status")),
        "{{TEMPLATE_NAME}}": text(dg.get("template_name")),
        "{{TEMPLATE_VERSION}}": text(dg.get("template_version")),
        "{{GENERATION_DATE}}": text(dg.get("generated_at")),
        "{{GENERATION_NOTES}}": text(notes),
        "{{TRACE_REQ_WITH_SOURCES}}": text(tc.get("requirements_with_sources"), "0"),
        "{{TRACE_REQ_WITHOUT_SOURCES}}": text(tc.get("requirements_without_sources"), "0"),
        "{{TRACE_REQ_WITH_AC}}": text(tc.get("requirements_with_acceptance_criteria"), "0"),
        "{{TRACE_REQ_WITHOUT_AC}}": text(tc.get("requirements_without_acceptance_criteria"), "0"),
    }
    return replacements


def synchronize_requirement_user_story_links(data: Dict[str, Any]) -> Dict[str, Any]:
    """Return a copy with requirement/user-story links synchronized both ways.

    Supports many-to-many links: one requirement can be linked to several user
    stories, and one user story can address several requirements. The helper
    merges links supplied on either side and ensures the traceability register
    contains the consolidated story IDs. It does not modify the source JSON.
    """
    result = copy.deepcopy(data)
    requirements = result.get("requirements", []) or []
    user_stories = result.get("user_stories", []) or []
    traceability = result.setdefault("traceability", {})
    mappings = traceability.setdefault("mappings", [])

    requirement_by_id = {
        item.get("requirement_id"): item
        for item in requirements
        if isinstance(item, dict) and item.get("requirement_id")
    }
    story_by_id = {
        item.get("user_story_id"): item
        for item in user_stories
        if isinstance(item, dict) and item.get("user_story_id")
    }

    # Start with the associations already recorded in the requirement and story arrays.
    links_by_requirement: Dict[str, List[str]] = {rid: [] for rid in requirement_by_id}

    def add_link(requirement_id: str, story_id: str) -> None:
        if requirement_id not in requirement_by_id:
            raise ValueError(
                f"User-story relationship references unknown requirement ID: {requirement_id}"
            )
        if story_id not in story_by_id:
            raise ValueError(
                f"Requirement relationship references unknown user-story ID: {story_id}"
            )
        if story_id not in links_by_requirement[requirement_id]:
            links_by_requirement[requirement_id].append(story_id)

    # Links may be supplied on either side; merge both directions.
    for requirement_id, requirement in requirement_by_id.items():
        for story_id in requirement.get("related_user_story_ids", []) or []:
            add_link(requirement_id, story_id)

    for story_id, story in story_by_id.items():
        for requirement_id in story.get("related_requirement_ids", []) or []:
            add_link(requirement_id, story_id)

    # Ensure each requirement and story carries the same relationship from its perspective.
    requirements_by_id = requirement_by_id
    for requirement_id, story_ids in links_by_requirement.items():
        requirements_by_id[requirement_id]["related_user_story_ids"] = story_ids
    for story_id, story in story_by_id.items():
        story["related_requirement_ids"] = [
            rid for rid, story_ids in links_by_requirement.items() if story_id in story_ids
        ]

    # Merge the synchronized IDs into existing traceability rows.
    mappings_by_requirement: Dict[str, List[dict]] = {}
    for mapping in mappings:
        if isinstance(mapping, dict) and mapping.get("requirement_id"):
            mappings_by_requirement.setdefault(mapping["requirement_id"], []).append(mapping)

    for requirement_id, story_ids in links_by_requirement.items():
        if not story_ids:
            continue
        existing = mappings_by_requirement.get(requirement_id, [])
        if not existing:
            requirement = requirement_by_id[requirement_id]
            mapping = {
                "mapping_id": f"MAP-{requirement_id}",
                "requirement_id": requirement_id,
                "source_references": requirement.get("source_references", []) or [],
                "related_gap_ids": [],
                "related_user_story_ids": list(story_ids),
                "related_decision_ids": [],
                "verification_method": None,
                "notes": ["Generated from the requirement-to-user-story relationship for traceability."],
            }
            mappings.append(mapping)
        else:
            for mapping in existing:
                current_ids = mapping.get("related_user_story_ids", []) or []
                mapping["related_user_story_ids"] = list(dict.fromkeys(current_ids + story_ids))

    return result


def table_rows(data: Dict[str, Any]) -> Dict[str, List[List[str]]]:
    def arr(path: str) -> List[dict]:
        value = get_path(data, path, [])
        return value if isinstance(value, list) else []
    rows: Dict[str, List[List[str]]] = {}

    for key, path, fields in [
        ("scope_in", "project_scope.in_scope", ["item_id","description","reason","status"]),
        ("scope_out", "project_scope.out_of_scope", ["item_id","description","reason","status"]),
        ("constraints", "constraints_assumptions.constraints", ["constraint_id","category","description","impact","status"]),
        ("assumptions", "constraints_assumptions.assumptions", ["assumption_id","description","owner_to_confirm","validation_due_date","status"]),
        ("requirements", "requirements", []),
        ("stakeholders", "key_stakeholders", []),
        ("success_metrics", "success_metrics", []),
        ("traceability", "traceability.mappings", []),
        ("gaps", "gaps", []),
        ("user_stories", "user_stories", []),
        ("discussions", "discussions", []),
        ("decisions", "decisions", []),
        ("dependencies", "dependencies", []),
        ("risks", "risks", []),
        ("open_questions", "open_questions", []),
        ("conflicts", "conflicts", []),
        ("approvals", "approvals", []),
    ]:
        items = arr(path)
        built: List[List[str]] = []
        for item in items:
            if key in ("scope_in", "scope_out", "constraints", "assumptions"):
                built.append([text(item.get(f), "") for f in fields])
            elif key == "requirements":
                built.append([
                    text(item.get("requirement_id"), ""),
                    text(item.get("title"), "") + "\n" + text(item.get("description"), ""),
                    text(item.get("category"), ""), text(item.get("priority"), ""),
                    text(item.get("status"), "") + " / " + text(item.get("approval_status"), ""),
                    ", ".join(item.get("source_stakeholder_ids", [])) or source_label(item.get("source_references")),
                    text(item.get("acceptance_criteria", []), "")
                ])
            elif key == "stakeholders":
                built.append([text(item.get("stakeholder_id"), ""), text(item.get("name"), "") + "\n" + text(item.get("designation"), ""), text(item.get("department"), ""), text(item.get("roles", []), ""), text(item.get("responsibilities", []), ""), text(item.get("approval_authority"), "") + "\n" + text(item.get("approval_authority_basis"), "")])
            elif key == "success_metrics":
                built.append([text(item.get("metric_id"), "") + "\n" + text(item.get("name"), ""), text(item.get("description"), "") + "\nMethod: " + text(item.get("measurement_method"), ""), text(item.get("baseline_value"), ""), text(item.get("target_value"), ""), text(item.get("unit"), "") + " / " + text(item.get("measurement_period"), ""), text(item.get("owner_stakeholder_id"), "") + " / " + text(item.get("status"), "")])
            elif key == "traceability":
                built.append([text(item.get("requirement_id"), ""), source_label(item.get("source_references")), text(item.get("related_gap_ids", []), ""), text(item.get("related_user_story_ids", []), ""), text(item.get("related_decision_ids", []), ""), text(item.get("verification_method"), "")])
            elif key == "gaps":
                built.append([text(item.get("gap_id"), ""), text(item.get("title"), "") + "\n" + text(item.get("description"), ""), text(item.get("gap_type"), ""), text(item.get("severity"), ""), text(item.get("assigned_to_stakeholder_id"), ""), text(item.get("recommended_question"), ""), text(item.get("status"), "")])
            elif key == "user_stories":
                built.append([text(item.get("user_story_id"), ""), text(item.get("story_statement"), ""), text(item.get("related_requirement_ids", []), ""), text(item.get("acceptance_criteria", []), ""), text(item.get("priority"), ""), text(item.get("status"), "") + " / " + text(item.get("approval_status"), "")])
            elif key == "discussions":
                consent = item.get("consent", {}) or {}
                built.append([text(item.get("discussion_id"), "") + "\n" + text(item.get("discussion_date"), ""), text(item.get("participant_ids", []), ""), text(item.get("discussion_type"), ""), "Consent: " + text(consent.get("consent_obtained"), "") + "\nNotice: " + text(consent.get("notice_version"), ""), text(item.get("summary"), ""), text(item.get("processing_status"), "")])
            elif key == "decisions":
                built.append([text(item.get("decision_id"), ""), text(item.get("description"), ""), text(item.get("made_by_stakeholder_id"), ""), text(item.get("authority_confirmed"), ""), text(item.get("decision_date"), ""), text(item.get("status"), "")])
            elif key == "dependencies":
                built.append([text(item.get("dependency_id"), ""), text(item.get("description"), ""), text(item.get("dependency_type"), ""), text(item.get("related_requirement_ids", []), ""), text(item.get("owner_stakeholder_id"), ""), text(item.get("status"), "")])
            elif key == "risks":
                built.append([text(item.get("risk_id"), ""), text(item.get("description"), ""), text(item.get("likelihood"), ""), text(item.get("impact"), ""), text(item.get("mitigation"), ""), text(item.get("owner_stakeholder_id"), "") + " / " + text(item.get("status"), "")])
            elif key == "open_questions":
                built.append([text(item.get("question_id"), ""), text(item.get("question"), "") + "\n" + text(item.get("reason"), ""), text(item.get("assigned_to_stakeholder_id"), ""), text(item.get("priority"), ""), text(item.get("related_requirement_ids", []), ""), text(item.get("status"), "")])
            elif key == "conflicts":
                positions = item.get("positions", []) or []
                pos_text = "\n".join((text(x.get("stakeholder_id"), "") + ": " + text(x.get("position"), "")) for x in positions if isinstance(x, dict))
                built.append([text(item.get("conflict_id"), ""), text(item.get("description"), "") + "\n" + pos_text, text(item.get("affected_requirement_ids", []), ""), text(item.get("resolution_status"), ""), text(item.get("resolution"), "")])
            elif key == "approvals":
                built.append([text(item.get("approval_id"), ""), text(item.get("approver_stakeholder_id"), "") + "\n" + text(item.get("approver_role"), ""), text(item.get("approval_scope"), ""), text(item.get("status"), ""), text(item.get("decision_date"), ""), text(item.get("comments"), "") + "\nEvidence: " + text(item.get("evidence_reference"), "")])
        rows[key] = built

    # Process-state tables: each process step is followed by its context.
    for key, state_path, expected_col3 in [
        ("current_process", "current_future_state.current_state", "pain_points"),
        ("future_process", "current_future_state.future_state", "pain_points"),
    ]:
        state = get_path(data, state_path, {}) or {}
        steps = state.get("steps", []) or []
        systems = state.get("systems", []) or []
        pains = state.get("pain_points", []) or []
        rules = state.get("business_rules", []) or []
        exceptions = state.get("exceptions", []) or []
        n = max(len(steps), len(systems), len(pains), len(rules), len(exceptions))
        built = []
        for i in range(n):
            detail = []
            if i < len(rules): detail.append("Rules: " + str(rules[i]))
            if i < len(exceptions): detail.append("Exceptions: " + str(exceptions[i]))
            built.append([
                str(steps[i]) if i < len(steps) else NOT_PROVIDED,
                str(systems[i]) if i < len(systems) else NOT_PROVIDED,
                str(pains[i]) if i < len(pains) else NOT_PROVIDED,
                "\n".join(detail) if detail else NOT_PROVIDED
            ])
        rows[key] = built

    # Revision history is a simple generated first-row record.
    rows["revision_history"] = [[text(data.get("schema_version"), "1.2.0"), text(get_path(data, "project.last_updated_at") or get_path(data, "project.created_at")), "Voice-Integrated-BA-Agent", "Generated from structured stakeholder requirements", "Draft / review"]]
    # Quality checks use the schema's review results.
    qcs = get_path(data, "validation.quality_checks", []) or []
    rows["quality_checks"] = [[text(q.get("check_name"), ""), text(q.get("status"), ""), text(q.get("details"), "")] for q in qcs if isinstance(q, dict)]
    return rows


def replace_in_paragraph(paragraph, replacements: Dict[str, str]) -> None:
    original = paragraph.text
    updated = original
    for token, value in replacements.items():
        updated = updated.replace(token, value)
    if updated != original:
        # Retain paragraph-level style and alignment. The template intentionally
        # keeps each merge field in a single paragraph to make replacement safe.
        paragraph.text = updated


def replace_tokens_in_container(container, replacements: Dict[str, str]) -> None:
    for paragraph in getattr(container, "paragraphs", []):
        replace_in_paragraph(paragraph, replacements)
    for table in getattr(container, "tables", []):
        for row in table.rows:
            for cell in row.cells:
                replace_tokens_in_container(cell, replacements)


def fill_repeat_tables(doc, rows_by_key: Dict[str, List[List[str]]]) -> None:
    for table in doc.tables:
        if len(table.rows) < 2:
            continue
        marker = table.rows[1].cells[0].text.strip()
        match = re.fullmatch(r"\[\[ROWS:([a-zA-Z0-9_]+)\]\]", marker)
        if not match:
            continue
        key = match.group(1)
        data_rows = rows_by_key.get(key, [])
        marker_tr = table.rows[1]._tr
        marker_tr.getparent().remove(marker_tr)
        if not data_rows:
            empty_row = table.add_row()
            trPr = empty_row._tr.get_or_add_trPr()
            if trPr.find(qn('w:cantSplit')) is None:
                trPr.append(OxmlElement('w:cantSplit'))
            cells = empty_row.cells
            for idx, cell in enumerate(cells):
                set_cell(cell, "No information captured / pending confirmation." if idx == 0 else "")
                if idx == 0:
                    shade_cell(cell, "F3F7FB")
            continue
        for row_data in data_rows:
            added_row = table.add_row()
            trPr = added_row._tr.get_or_add_trPr()
            if trPr.find(qn('w:cantSplit')) is None:
                trPr.append(OxmlElement('w:cantSplit'))
            cells = added_row.cells
            for idx, cell in enumerate(cells):
                value = row_data[idx] if idx < len(row_data) else ""
                set_cell(cell, value, font_size=7.7)
                if len(table.rows) % 2 == 0:
                    shade_cell(cell, "F6F9FC")


def validate_json(data: Dict[str, Any], schema_path: Optional[str]) -> None:
    if not schema_path:
        return
    path = Path(schema_path)
    if not path.exists():
        raise FileNotFoundError(f"Schema file not found: {path}")
    try:
        from jsonschema import Draft202012Validator, FormatChecker
    except ImportError as exc:
        raise RuntimeError("Install jsonschema to validate input: python -m pip install jsonschema") from exc
    schema = json.loads(path.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = sorted(validator.iter_errors(data), key=lambda e: list(e.absolute_path))
    if errors:
        preview = []
        for err in errors[:25]:
            location = ".".join(str(part) for part in err.absolute_path) or "<root>"
            preview.append(f"- {location}: {err.message}")
        extra = f"\n... and {len(errors)-25} more errors" if len(errors) > 25 else ""
        raise ValueError("Input JSON does not match the supplied BRD schema:\n" + "\n".join(preview) + extra)


def generate_brd(data_path: str, template_path: str, output_path: str, schema_path: Optional[str] = None) -> Path:
    data_file = Path(data_path)
    template_file = Path(template_path)
    output_file = Path(output_path)
    if not data_file.exists():
        raise FileNotFoundError(f"BRD JSON not found: {data_file}")
    if not template_file.exists():
        raise FileNotFoundError(f"DOCX template not found: {template_file}")
    data = json.loads(data_file.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Top-level BRD JSON must be an object.")
    validate_json(data, schema_path)
    data = synchronize_requirement_user_story_links(data)
    document = Document(str(template_file))
    fill_repeat_tables(document, table_rows(data))
    replacements = build_replacements(data)
    replace_tokens_in_container(document, replacements)
    for section in document.sections:
        replace_tokens_in_container(section.header, replacements)
        replace_tokens_in_container(section.footer, replacements)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    document.save(output_file)
    return output_file


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate i-Connectresources BRD DOCX from structured JSON.")
    parser.add_argument("--data", required=True, help="Input BRD JSON file")
    parser.add_argument("--template", default="iConnect_BRD_Template.docx", help="DOCX template path")
    parser.add_argument("--output", required=True, help="Output DOCX path")
    parser.add_argument("--schema", default=None, help="Optional brd_schema.json path for strict validation")
    args = parser.parse_args()
    result = generate_brd(args.data, args.template, args.output, args.schema)
    print(f"BRD generated successfully: {result.resolve()}")


if __name__ == "__main__":
    main()
