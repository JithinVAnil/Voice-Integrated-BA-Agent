"""Step 3 — BRD JSON -> .docx.

STATUS: STUB — awaiting Jithin's docx generator.

Needed from Jithin:
  1. Function signature, expected to be:
         generate(brd_json: dict, template_path: str) -> str   # returns output file path
     (if his differs, adapt this wrapper only — the pipeline keeps the same call)
  2. The Word template with {{placeholder}} names (drop it at config.TEMPLATE_PATH)
  3. Confirmation the template covers all 8 sections + traceability table

A minimal local fallback is included so the pipeline is end-to-end testable
today; it produces a readable (unbranded) .docx. Swap to Jithin's generator
by setting USE_JITHIN_GENERATOR = True once delivered.
"""

from __future__ import annotations

import json
from pathlib import Path

from config import OUTPUT_DIR, SCHEMA_PATH, TEMPLATE_PATH

USE_JITHIN_GENERATOR = False  # flip when his script lands


def generate_docx(brd_json: dict, output_name: str = "BRD_Output") -> Path:
    """Produce the BRD Word document from structured BRD JSON."""
    if USE_JITHIN_GENERATOR:
        from jithin_docx import generate  # his module, dropped into this folder

        return Path(generate(brd_json, str(TEMPLATE_PATH)))

    return _fallback_generate(brd_json, output_name)


def _fallback_generate(brd_json: dict, output_name: str) -> Path:
    """Minimal .docx writer (no template) — proves the pipeline end-to-end."""
    from docx import Document

    OUTPUT_DIR.mkdir(exist_ok=True)
    path = OUTPUT_DIR / f"{output_name}.docx"

    doc = Document()
    doc.add_heading(brd_json.get("project_name") or "Business Requirements Document", level=0)

    sections = brd_json.get("sections", {})
    headings = {
        "executive_summary": "1. Executive Summary",
        "main_project_objective": "2. Main Project Objective",
        "scope": "3. Scope",
        "requirements_overview": "4. Requirements",
        "key_stakeholders": "5. Key Stakeholders",
        "current_vs_future_state": "6. Current vs Future State",
        "constraints_and_assumptions": "7. Constraints and Assumptions",
        "success_metrics": "8. Success Metrics",
    }
    for key, title in headings.items():
        value = sections.get(key)
        doc.add_heading(title, level=1)
        doc.add_paragraph(_render(value) if value else "Pending clarification.")

    # Requirements table
    doc.add_heading("Functional / Non-Functional Requirements", level=1)
    reqs = brd_json.get("requirements", [])
    if reqs:
        table = doc.add_table(rows=1, cols=5)
        table.style = "Light Grid Accent 1"
        for i, h in enumerate(["Code", "Type", "Title", "Description", "Status"]):
            table.rows[0].cells[i].text = h
        for r in reqs:
            cells = table.add_row().cells
            cells[0].text = str(r.get("req_code", ""))
            cells[1].text = str(r.get("type", ""))
            cells[2].text = str(r.get("title", ""))
            cells[3].text = str(r.get("description", ""))
            cells[4].text = str(r.get("status", ""))
    else:
        doc.add_paragraph("Pending clarification.")

    # Traceability
    doc.add_heading("Requirements Traceability", level=1)
    trace = brd_json.get("traceability", [])
    if trace:
        table = doc.add_table(rows=1, cols=4)
        table.style = "Light Grid Accent 1"
        for i, h in enumerate(["Requirement", "Source Stakeholder", "Role", "Date"]):
            table.rows[0].cells[i].text = h
        for t in trace:
            cells = table.add_row().cells
            cells[0].text = str(t.get("req_code", ""))
            cells[1].text = str(t.get("source_stakeholder", ""))
            cells[2].text = str(t.get("source_role", ""))
            cells[3].text = str(t.get("date", ""))
    else:
        doc.add_paragraph("No traceability records.")

    # Gaps / conflicts
    gaps = brd_json.get("gaps_and_conflicts", [])
    if gaps:
        doc.add_heading("Gaps and Conflicts", level=1)
        for g in gaps:
            doc.add_paragraph(
                f"[{g.get('type', 'GAP')}] {g.get('description', '')}",
                style="List Bullet",
            )

    doc.save(path)
    return path


def _render(value) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return "\n".join(f"• {item}" if not isinstance(item, dict) else f"• {json.dumps(item)}" for item in value)
    if isinstance(value, dict):
        return "\n".join(f"{k}: {v}" for k, v in value.items())
    return str(value)


if __name__ == "__main__":
    # Smoke test with whatever JSON is in output/
    sample = json.loads((OUTPUT_DIR / "BRD_Sample.json").read_text(encoding="utf-8")) if (
        OUTPUT_DIR / "BRD_Sample.json"
    ).exists() else json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    print("Run via main.py instead — this wrapper is for quick checks.")
