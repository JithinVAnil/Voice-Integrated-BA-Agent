i-Connectresources | Voice-Integrated-BA-Agent
BRD TEMPLATE PACKAGE

FILES
- iConnect_BRD_Template.docx : Branded Word template with merge fields and repeatable table markers.
- generate_brd.py             : Python generator that fills the template from structured BRD JSON.
- brd_schema.json             : Canonical JSON Schema contract (v1.2.0), included if supplied with this package.

REQUIREMENTS
- Python 3.10+
- python-docx
- jsonschema (recommended when using --schema)

INSTALL
  python -m pip install python-docx jsonschema

RUN FROM THE FOLDER CONTAINING THE FILES
  python generate_brd.py --data BRD_Project.json --template iConnect_BRD_Template.docx --output BRD_Project.docx --schema brd_schema.json

PYTHON GENERATOR SIGNATURE
  generate_brd(data_path: str, template_path: str, output_path: str, schema_path: Optional[str] = None) -> pathlib.Path

EXPECTED INPUT
The JSON input must follow brd_schema.json v1.2.0. The generator maps the schema's eight BRD sections and supporting records into the Word template. Repeated arrays are rendered as Word tables. Missing values are shown as "Not provided" or "No information captured / pending confirmation" rather than invented.

REQUIREMENT-TO-USER-STORY RELATIONSHIP (UPDATED IN v1.2.0)
- One requirement ID can be linked to multiple user stories.
- One user story can also relate to multiple requirement IDs.
- Keep requirement.related_user_story_ids and user_story.related_requirement_ids consistent.
- The generator synchronizes links declared on either side and carries the combined user story IDs into the Requirement Traceability table.
- It rejects links to requirement IDs or user story IDs that do not exist in the same BRD JSON.
- Example: REQ-001.related_user_story_ids = [US-001, US-002]; both US-001.related_requirement_ids and US-002.related_requirement_ids include REQ-001.

REPEATABLE TABLE KEYS
revision_history, scope_in, scope_out, requirements, stakeholders, current_process, future_process, constraints, assumptions, success_metrics, traceability, gaps, user_stories, discussions, decisions, dependencies, risks, open_questions, conflicts, quality_checks, approvals.

IMPORTANT INTEGRATION NOTES FOR NAMAN
1. Confirm the existing pipeline's JSON output matches brd_schema.json v1.2.0.
2. Pass the pipeline output JSON path to generate_brd.py after schema validation.
3. Keep schema validation enabled in the integration environment.
4. Do not mark requirements, decisions or approvals as approved unless the authorised stakeholder explicitly approves them.
5. Review generated output with representative transcripts and the organisation's actual template requirements before production use.
6. This generator creates the formatted DOCX. It does not itself capture consent, authenticate users, store project memory, or decide business approvals; those remain responsibilities of the connected application/workflow.

TEMPLATE PLACEHOLDER FIELDS
The first eight numbered BRD sections match the organisation's required structure: Executive Summary; Main Project Objective; Project Scope; Requirements; Key Stakeholders; Current vs Future State; Constraints / Assumptions; Success Metrics. Additional numbered sections cover traceability, gaps, user stories and supporting governance registers. The DOCX includes placeholders for project metadata, executive summary, objective, scope summary, current/future state, traceability coverage, validation, approvals and generation metadata. Repeating collections use [[ROWS:<key>]] markers embedded in template tables.

Branding: i-Connectresources | powered by i-Connectresources
