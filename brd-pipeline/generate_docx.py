"""Step 3 — BRD JSON -> .docx using Jithin's iConnect template package.

Jithin's deliverable (received 17 Dec 2026):
    generate_brd(data_path, template_path, output_path, schema_path) -> Path
    template: template/iConnect_BRD_Template.docx   (36 merge tokens, 21 table markers)
    schema:   brd_schema.json (v1.2.0) — validated before generation

Wired as the default. The minimal fallback writer is kept for use without the
template (e.g. quick checks) by setting USE_JITHIN_GENERATOR = False.
"""

from __future__ import annotations

import json
from pathlib import Path

from config import OUTPUT_DIR, SCHEMA_PATH, TEMPLATE_PATH

GENERATOR_PATH = Path(__file__).resolve().parent / "generate_brd.py"


def _jithin_available() -> bool:
    return GENERATOR_PATH.exists() and TEMPLATE_PATH.exists()


def generate_docx(brd_json: dict, output_name: str = "BRD_Output") -> Path:
    """Produce the branded BRD Word document from structured BRD JSON."""
    if _jithin_available():
        from generate_brd import generate_brd

        OUTPUT_DIR.mkdir(exist_ok=True)
        json_path = OUTPUT_DIR / f"{output_name}.json"
        json_path.write_text(
            json.dumps(brd_json, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        out_path = OUTPUT_DIR / f"{output_name}.docx"
        # Jithin's signature: file paths in, Path out — schema validation included
        return Path(generate_brd(
            data_path=str(json_path),
            template_path=str(TEMPLATE_PATH),
            output_path=str(out_path),
            schema_path=str(SCHEMA_PATH),
        ))

    return _fallback_generate(brd_json, output_name)


def _fallback_generate(brd_json: dict, output_name: str) -> Path:
    """Minimal .docx writer (no template) — used only if the template is missing."""
    from docx import Document

    OUTPUT_DIR.mkdir(exist_ok=True)
    path = OUTPUT_DIR / f"{output_name}.docx"

    doc = Document()
    doc.add_heading(brd_json.get("project", {}).get("project_name") or "Business Requirements Document", level=0)

    summary = (brd_json.get("executive_summary") or {}).get("content")
    doc.add_heading("1. Executive Summary", level=1)
    doc.add_paragraph(summary or "Pending clarification.")

    doc.add_heading("Requirements", level=1)
    reqs = brd_json.get("requirements") or []
    if reqs:
        table = doc.add_table(rows=1, cols=5)
        table.style = "Light Grid Accent 1"
        for i, h in enumerate(["ID", "Title", "Category", "Priority", "Status"]):
            table.rows[0].cells[i].text = h
        for r in reqs:
            cells = table.add_row().cells
            cells[0].text = str(r.get("requirement_id", ""))
            cells[1].text = str(r.get("title", ""))
            cells[2].text = str(r.get("category", ""))
            cells[3].text = str(r.get("priority") or "")
            cells[4].text = str(r.get("status", ""))
    else:
        doc.add_paragraph("Pending clarification.")

    doc.save(path)
    return path
