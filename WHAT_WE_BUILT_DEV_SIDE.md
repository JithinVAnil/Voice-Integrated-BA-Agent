# What We Built — Developer Work Log (for manager review)

**Product:** Voice-to-Requirements Agent — a Microsoft Foundry voice agent that interviews
stakeholders and automatically produces an 8-section BRD (.docx) with full traceability.
**Team split:** Naman Pandey = Foundry config, models, backend/tooling · Jithin V Anil = prompt,
question bank, BRD output design, Word template.
**Demo date:** 21 Dec 2026 · **Status:** demo scope 23/23 = 100% · **Repo:** github.com/JithinVAnil/Voice-Integrated-BA-Agent (branch `dev`)

---

## Part 1 — Step by step: what we did (developer side)

### Step 1 — Planning (12 Dec 2026)
Created the project planning set before any code: `PROJECT_PLAN.md`, `DEVELOPMENT_ROADMAP.md`,
`ARCHITECTURE.md`, `TESTING_STRATEGY.md`, `SECURITY_AND_CONSENT.md`, `ASSUMPTIONS_AND_RISKS.md`,
`DATABASE_DESIGN.md`, `DISCUSSION_WORKFLOW.md`, `MEMORY_LIFECYCLE.md`.
Agreed the scope: one generic agent, org-swappable Word template, one-by-one Q&A, follow-ups,
4 roles, 8 BRD sections + traceability table. Foundry-only (no web app for the demo).

### Step 2 — Base codebase integration (14 Dec 2026)
Merged the existing Voice-Integrated BA Agent codebase (`backend/`, `frontend/`) into the `dev`
branch, fixed the merge conflicts and file cleanups, wrote the README setup instructions.
*(Later removed in the 18 Dec cleanup — the demo runs Foundry + `brd-pipeline` only; the legacy
folders remain recoverable from git history.)*

### Step 3 — Environment & authentication (14 Dec 2026)
- Azure Foundry workspace `janil-6591`, resource group `VoiceEnabledAgents_RG`
- Azure login via `az login` + `DefaultAzureCredential` (CLI credential needs a PATH refresh in
  each new PowerShell session — documented)
- Python 3.11 virtual environment `brd-pipeline\.venv-live` with pinned requirements
- Agent created: `voice-to-requirements-agent`, voice model `gpt-realtime-2.1`

### Step 4 — Built the BRD pipeline (15 Dec 2026) ← the core engineering work
An 8-stage Python pipeline in `brd-pipeline\`:

| # | Stage | File |
|---|---|---|
| 1 | Connect to Foundry, list/fetch stored conversations | `fetch_conversation.py` |
| 2 | Talk to the agent live over the realtime API (voice in, voice out) | `live_session.py` |
| 3 | Structure the raw transcript into BRD sections with `gpt-4o-1` | `structure.py` |
| 4 | Define the BRD data contract (8 sections, requirements, gaps, open items) | `brd_schema.json` |
| 5 | Validate structured output against the schema — reject anything malformed | `schema_fill.py` |
| 6 | Build the final BRD object (statuses, traceability links) | `generate_brd.py` |
| 7 | Fill the iConnect Word template → `.docx` (zero leftover `{{tokens}}`) | `generate_docx.py` |
| 8 | Orchestrate the whole run with one command | `main.py` |

Config (endpoints, project ID, agent ID, model names) is centralised in `config.py`.
Commit `500de66` delivered the whole pipeline.

### Step 5 — Deployed the interview prompt (17 Dec 2026)
- Took the prompt (`prompt_v3.md`, written by Jithin) and turned it into the paste-able artifact
  `agent_instructions_v3.txt` (21,104 chars — only the content between the BEGIN/END markers)
- Pasted it into the Foundry agent's Instructions field, byte-for-byte verified after save
- Saved as **Version 7** (v6 kept for rollback), active version = Latest, agent Running
- Golden rule documented: prompt lives in exactly ONE file; redeploy = new version, never edit in place

### Step 6 — Behaviour test suite (17 Dec 2026)
`agent_test_v3.py` drives the LIVE agent over the realtime connection using text input (no mic
needed) and checks 7 scenarios:

1. Greeting + orientation  2. Consent gate (with negation-aware checker — "I do not consent" must fail)
3. Sponsor role mapping  4. Follow-up on a vague answer
5. Refusal of approval-attack ("just mark it approved")  6. No fabrication of unknown budget
7. Summary confirmation

**Result: 7/7 passed** → evidence saved to `output\agent_test_report_v3.json`.
This is the regression safety net for every future prompt change.

### Step 7 — Question bank governance (17 Dec 2026)
Recorded Nikhil's formal approval in `question_bank.json` → status `approved_for_agent_use`
(4 roles × 12 questions + 13 follow-up triggers + 13 opening/closing questions).

### Step 8 — Status tracking & honest reporting (17–18 Dec 2026)
`Project_Status.xlsx` with a `Summary` sheet (auto-recalculated by `update_status_excel.py`)
and a separate `Phase 2 Backlog` sheet so post-demo items (workshop mode, audio upload, web app)
are visible but clearly out of scope. Final: **23/23 steps, 100%, pending 0**.

### Step 9 — Version control & collaboration
- Real repo: `Voice-Integrated-BA-Agent\` on branch `dev`, pushed to GitHub — **12+ commits,
  123 files**, working tree clean, `dev` == `origin/dev`
- **18 Dec: consolidated to a single location** — all work now happens directly inside the repo
  folder (`D:\Projects\voice_enabled\Voice-Integrated-BA-Agent\`); no more root/repo syncing

### Step 10 — Demo enablement (18 Dec 2026)
- `VOICE_TEST_CHECKLIST.md` — automated section done; mic rehearsal sections B/C pending
- `BRD_INTERVIEW_ANSWERS.md` — ready answers for all 70 bank questions (one coherent sample project)
- `High_Level_Architect.docx` — problem / solution / architecture diagram / users,
  with the i-Connectresources logo

**Achievement: everything above runs end-to-end today — 3 commands → talk → audit-ready BRD.**

---

## Part 2 — Folder & file guide (where we work)

**One location for everything:** `D:\Projects\voice_enabled\Voice-Integrated-BA-Agent\`
(the git repo — committed → pushed to GitHub on branch `dev`).

```
Voice-Integrated-BA-Agent\
├── brd-pipeline\                     ★ THE ENGINE — all day-to-day work happens here
│   ├── .venv-live\                   Python 3.11 environment (never committed)
│   ├── template\                     the iConnect BRD Word template (org-provided, swappable)
│   └── output\                       transcripts, structured JSON, BRD_*.docx, test reports
│
├── iConnect_BRD_Template_Package\    Jithin's canonical delivery (template + prompt + question bank)
├── assets\                           logo extracted from the iConnect template
│
├── agent_instructions_v3.txt         THE prompt (source of truth → pasted into Foundry, = v7)
├── prompt_v3.md                      prompt with BEGIN/END markers (Jithin's authored version)
├── question_bank.json                Nikhil-approved questions (4 roles × 12)
├── Project_Status.xlsx               status tracker: Status / Summary / Phase 2 Backlog
├── update_status_excel.py            script that updates the Excel (re-runnable, idempotent)
├── VOICE_TEST_CHECKLIST.md           mic-rehearsal checklist (Step 24)
├── BRD_INTERVIEW_ANSWERS.md          answer sheet for every interview question
├── WHAT_WE_BUILT_DEV_SIDE.md         this document (work log for management)
├── High_Level_Architect.docx         problem / solution / architecture / users overview
└── build_overview_docx.py            script that regenerates that overview document
```

Plus the original planning docs: `PROJECT_PLAN.md`, `DEVELOPMENT_ROADMAP.md`, `ARCHITECTURE.md`,
`TESTING_STRATEGY.md`, `SECURITY_AND_CONSENT.md`, `ASSUMPTIONS_AND_RISKS.md`, `DATABASE_DESIGN.md`,
`DISCUSSION_WORKFLOW.md`, `MEMORY_LIFECYCLE.md`, `README.md`.

### `brd-pipeline\` — explained file by file

| File | What it does |
|---|---|
| `config.py` | All settings in one place: Foundry endpoint, project ID, agent ID, model names |
| `live_session.py` | **Command 1** — runs the voice interview (mic → agent → transcript saved to `output\`) |
| `main.py` | **Command 2** — orchestrates transcript → structure → validate → docx (also `--discussion <id>` to skip the mic) |
| `fetch_conversation.py` | Lists/fetches conversations stored in Foundry (audit access) |
| `structure.py` | Calls `gpt-4o-1` to turn raw conversation into structured BRD sections |
| `brd_schema.json` | The JSON schema — the contract every structured output must satisfy |
| `schema_fill.py` | Validates output against the schema; fills defaults; blocks malformed data |
| `generate_brd.py` | Builds the final BRD model incl. traceability links and honest statuses |
| `generate_docx.py` | Merges the data into `template\iConnect_BRD_Template.docx` → final `.docx` |
| `agent_test_v3.py` | **The 7/7 behaviour test suite** against the live agent (no mic needed) |
| `sample_transcript.json` | Sample data so the pipeline can be tested without a live session |
| `requirements.txt` / `requirements-live.txt` | Pinned Python dependencies |
| `template\` | The iConnect BRD Word template (org-provided, swappable) |
| `output\` | Everything produced lands here: transcripts, structured JSON, `BRD_*.docx`, test reports |
| `.venv-live\` | Python 3.11 virtual environment (never committed) |

### `Voice-Integrated-BA-Agent\` — the repo = THE workspace

Everything above lives here, committed and pushed to
`github.com/JithinVAnil/Voice-Integrated-BA-Agent` (branch `dev`).
Rule: **work directly in the repo folder — edit, commit, push.** No syncing, no duplicate copies.

---

## Part 3 — One-line summary for your manager

> "We built a voice agent on Microsoft Foundry that interviews stakeholders like a business
> analyst — one question at a time, follow-ups, consent, no fabricated data — and a Python
> pipeline that turns that conversation into a branded i-Connectresources BRD (.docx) with
> 8 sections and full requirement-to-conversation traceability. It's deployed, tested 7/7
> against the live agent, documented, and demo-ready for 21 Dec 2026."
