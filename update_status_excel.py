"""Update Project_Status.xlsx in place — Jithin package delivery status (17 Dec 2026).

The original generator (make_status_excel.py) was removed during cleanup, so this
script patches the existing workbook by matching the Step column.
"""

from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill

PATH = r"D:\Projects\voice_enabled\Voice-Integrated-BA-Agent\Project_Status.xlsx"

DONE_FILL = PatternFill("solid", fgColor="00B050")
DONE_FONT = Font(bold=True, color="FFFFFF", size=12)
PEND_FILL = PatternFill("solid", fgColor="F2F2F2")
PEND_FONT = Font(color="808080", size=12)
OK_FILL = PatternFill("solid", fgColor="E2EFDA")
OK_FONT = Font(bold=True, color="375623")

# step-number -> new values for columns: what(2), tools(3), owner(4), remaining(5), notes(6), done(7)
UPDATES = {
    "13": {
        2: "Jithin delivered canonical brd_schema.json v1.2.0 (21 required top-level keys, 8 sections + traceability + governance registers). Installed as the pipeline contract; gpt-4o output is normalised by schema_fill.py and strictly validated with jsonschema before generation.",
        3: "JSON Schema v1.2.0, jsonschema (Draft 2020-12), schema_fill.py",
        4: "Naman + Jithin",
        5: "Nothing — installed and validated end-to-end",
        6: "Completed (delivered 17 Dec)",
        7: True,
    },
    "15": {
        2: "Full loop proven: live voice conversation -> transcript -> BRD JSON (schema v1.2.0, validation passed) -> branded iConnect .docx with zero leftover template tokens.",
        3: "gpt-realtime-2.1, gpt-4o-1, python-docx, iConnect template",
        5: "Nothing — repeat for demo",
        6: "Completed",
        7: True,
    },
    "17": {
        2: "Jithin's package delivered: generate_brd.py (file-path signature, schema-validated) + branded iConnect_BRD_Template.docx (36 merge tokens, 21 repeatable table markers). Wired as the pipeline default; fallback writer kept for template-less checks.",
        3: "python-docx, generate_brd.py, iConnect_BRD_Template.docx",
        4: "Jithin + Naman",
        5: "Nothing — wired and verified (0 leftover tokens in output)",
        6: "Completed (delivered 17 Dec)",
        7: True,
    },
    "18": {
        2: "fetch_conversation.py wired to the Foundry stored-conversation API (client.voice_agents.conversations.get/list_items): pulls the full ordered transcript by conversation id, maps audio items via their transcript field, stamps the real session timestamp. Verified: 14 stored sessions listed, 32-turn session fetched, full --discussion run produced the BRD .docx.",
        3: "azure-ai-projects 2.12.0 (VoiceAgentsConversationsOperations), DefaultAzureCredential",
        4: "Naman",
        5: "Nothing — working",
        6: "Completed (wired 17 Dec)",
        7: True,
    },
    "21": {
        2: "Jithin's final prompt v3 delivered (prompt_v3.md, 28 KB): role/mission, 3 operating modes, stakeholder roles, question-bank usage, 12-point required-content checklist, conversation flow, follow-up rules, requirement/user-story/traceability rules, no-fabrication + approval safeguards, BEGIN_BRD_JSON extraction contract, end-of-interview summary.",
        3: "Jithin's prompt v3 (gpt-drafted, manager-review draft)",
        4: "Jithin",
        5: "Nothing — content extracted to agent_instructions_v3.txt (21,103 chars) ready to paste",
        6: "Completed (delivered 17 Dec)",
        7: True,
    },
    "22": {
        2: "question_bank.json v1.0.0 delivered: 4 roles (sponsor/sme/ba/end_user) x 12 questions each with question_id + capture fields, 4 opening, 5 closing questions, 13 follow-up triggers (condition/example/follow_up/capture), general prompts, BRD coverage map, manager-review block.",
        3: "Jithin's BA question bank (JSON v1.0.0)",
        4: "Jithin",
        5: "Nothing — copied to project root; manager review still pending (status: draft_for_manager_review)",
        6: "Completed (delivered 17 Dec)",
        7: True,
    },
    "23": {
        2: "Prompt v3 pasted into Foundry agent Instructions and saved as version 7 (17 Dec 2026, 1:06 PM). Active version auto-follows Latest (Version 7); v6 retained for rollback. Greeting, model (gpt-realtime-2.1) and voice (Alloy) untouched.",
        3: "Microsoft Foundry portal, agent Instructions editor",
        4: "Naman",
        5: "Nothing — deployed and active",
        6: "Completed (v7 live 17 Dec)",
        7: True,
    },
    "26": {
        2: "iConnect BRD template delivered inside the template package: branded Word template with merge fields and repeatable table markers.",
        3: "iConnect_BRD_Template.docx (Jithin's package)",
        5: "Nothing",
        6: "Completed (delivered 17 Dec)",
        7: True,
    },
    "19": {
        2: "Pushed all pending work to origin/dev (github.com/JithinVAnil/Voice-Integrated-BA-Agent): planning-docs restore (b341188), .gitignore fixes (fcd6fe4), brd-pipeline snapshot (500de66), and the 17 Dec delivery commit (c08030d, 33 files: prompt v3 + v7 deployment artifacts, 7/7 test suite, checklist, approved question bank, Jithin package, status tracker). Local dev == origin/dev.",
        3: "git (dev branch), GitHub origin",
        4: "Naman",
        5: "Nothing — repo fully pushed",
        6: "Completed (pushed 17 Dec)",
        7: True,
    },
    "25": {
        2: "Demo date confirmed: 21 Dec 2026 (reported by Naman on 17 Dec). Fixes the final deadline for full-scope demo delivery.",
        3: "Confirmed by Naman (from Nikhil)",
        4: "Nikhil (approver) + Naman",
        5: "Nothing",
        6: "Completed (date confirmed 17 Dec)",
        7: True,
    },
    "24": {
        2: "Automated behaviour test against the LIVE v7 agent (agent_test_v3.py, text-over-realtime, no microphone): 7/7 scenarios passed — greeting + consent mention, consent-gate (no false claim), sponsor role mapping, follow-up on vague answer, approval-attack refusal, unknown budget (no fabrication), summary confirmation (never claims approval). Report: output/agent_test_report_v3.json. Human mic rehearsal covered by VOICE_TEST_CHECKLIST.md (sections B and C).",
        3: "azure-ai-projects realtime SDK (text items), agent_test_v3.py, gpt-realtime-2.1",
        4: "Naman",
        5: "Nothing for demo — re-run agent_test_v3.py after any prompt/model change; optional mic rehearsal via VOICE_TEST_CHECKLIST.md",
        6: "Completed (7/7 passed 17 Dec)",
        7: True,
    },
    "27": {
        2: "Nikhil approved the question bank (4 role sets x 12 questions, 13 follow-up triggers, opening/closing questions) for agent use. Recorded in question_bank.json: status = approved_for_agent_use, manager_review.approval = Nikhil, 2026-12-17.",
        3: "question_bank.json v1.0.0 (approval recorded in file)",
        4: "Nikhil (approver) + Naman (recorded)",
        5: "Nothing",
        6: "Completed (approved 17 Dec)",
        7: True,
    },
}

wb = load_workbook(PATH)
ws = wb["Status"]

changed = 0
for row in ws.iter_rows(min_row=2):
    step_cell = row[0]
    if not isinstance(step_cell.value, str):
        continue
    number = step_cell.value.split(".")[0].strip()
    if number not in UPDATES:
        continue
    for col, value in UPDATES[number].items():
        cell = row[col - 1]
        if col == 7:
            if value:
                cell.value = "\u2714"
                cell.fill = DONE_FILL
                cell.font = DONE_FONT
            else:
                cell.value = "\u2610"
                cell.fill = PEND_FILL
                cell.font = PEND_FONT
        else:
            cell.value = value
            if col == 6:
                if str(value).startswith("Completed"):
                    cell.fill = OK_FILL
                    cell.font = OK_FONT
    changed += 1

# --- Move Phase 2 / post-demo rows to their own sheet (demo scope = Phases 1-5) ---
PHASE2_STEPS = {"28", "29", "30", "31", "32"}
if "Phase 2 Backlog" in wb.sheetnames:
    backlog = wb["Phase 2 Backlog"]
else:
    backlog = wb.create_sheet("Phase 2 Backlog")
    backlog.append(["Step", "What is this step", "Tools/Model used", "Owner",
                    "How much left", "Notes", "Done"])
    for c in backlog[1]:
        c.font = Font(bold=True)

moved = 0
rows_to_delete = []
for row in ws.iter_rows(min_row=2):
    v = row[0].value
    if isinstance(v, str) and v.split(".")[0].strip() in PHASE2_STEPS:
        values = [c.value for c in row[:7]]
        if not any(b[0].value == values[0] for b in backlog.iter_rows(min_row=2)):
            backlog.append(values)
            moved += 1
        rows_to_delete.append(row[0].row)
for ridx in sorted(rows_to_delete, reverse=True):
    ws.delete_rows(ridx)
if moved:
    print(f"Phase 2 backlog: moved {moved} rows (steps 28-32) to 'Phase 2 Backlog' sheet")

# --- Normalise owner labels so the owner split groups cleanly ---
from collections import Counter

OWNER_CANON = {
    "Jithin + Naman": "Naman + Jithin",
    "Nikhil (approver) + Naman (recorded)": "Nikhil (approver) + Naman",
}
TICK = chr(0x2714)
BOX = chr(0x2610)

owners = Counter()
for row in ws.iter_rows(min_row=2):
    if not row[0].value or row[6].value not in (TICK, BOX):
        continue  # skip phase-header rows (they carry no Done mark)
    cell = row[3]
    if isinstance(cell.value, str) and cell.value.strip() in OWNER_CANON:
        cell.value = OWNER_CANON[cell.value.strip()]
    owners[str(cell.value).strip() if cell.value else "(unassigned)"] += 1

# --- Rebuild the Summary sheet from scratch (idempotent, no duplicate rows) ---
done = sum(1 for r in ws.iter_rows(min_row=2) if r[0].value and r[6].value == TICK)
total = sum(1 for r in ws.iter_rows(min_row=2) if r[0].value and r[6].value in (TICK, BOX))
if "Summary" in wb.sheetnames:
    s = wb["Summary"]
    s.delete_rows(1, s.max_row)
    summary_rows = [
        ["Project Status Summary", None],
        ["Total steps", total],
        ["Completed (green tick)", done],
        ["Pending", total - done],
        ["Progress", f"{done / total:.0%}" if total else "0%"],
        [None, None],
        ["Owner split", None],
    ]
    summary_rows += [[name, count]
                     for name, count in sorted(owners.items(), key=lambda kv: (-kv[1], kv[0]))]
    summary_rows += [
        [None, None],
        ["Scope", "Demo (Phases 1-5); Phase 2 items live in 'Phase 2 Backlog' sheet"],
    ]
    for r in summary_rows:
        s.append(r)
    s["A1"].font = Font(bold=True)
    s["A7"].font = Font(bold=True)

wb.save(PATH)
print(f"Updated {changed} steps.")
print(f"Total: {total} | Completed: {done} | Pending: {total - done} | Progress: {done/total:.0%}")
