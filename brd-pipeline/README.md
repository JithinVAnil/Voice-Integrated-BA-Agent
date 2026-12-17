# BRD Pipeline (Foundry-only)

Turns a completed voice-agent conversation into a branded BRD `.docx`.

```
[Live voice session]                          [Local transcript file]
 live_session.py                                   │
      │  microphone → agent → turns                │
      ▼                                            │
 output/live_transcript.json ──────────────────────┤
                                                   ▼
        1. fetch_conversation.py   (local file ✅ / Foundry API ⏳ stub)
                                                   ▼
                                              raw transcript
                                                   │  2. structure.py  (gpt-4o-1 → schema v1.2.0 JSON)
                                                   │     + schema_fill.py (normalise) + jsonschema (strict validate)
                                                   ▼
                                              BRD JSON (v1.2.0)
                                                   │  3. generate_docx.py → generate_brd.py + iConnect_BRD_Template.docx
                                                   ▼
                                              output/BRD_<project>.docx
```

## Setup
```powershell
cd brd-pipeline
python -m venv .venv-live
.\.venv-live\Scripts\pip install -r requirements.txt      # openai, python-docx, jsonschema, azure-identity
.\.venv-live\Scripts\pip install -r requirements-live.txt # azure-ai-projects[voice], pyaudio (voice session)
az login   # required: auth uses DefaultAzureCredential
```

## Run
```powershell
# 1. Talk to the agent (saves output/live_transcript.json)
.\.venv-live\Scripts\python.exe live_session.py

# 2. Convert transcript → BRD .docx
.\.venv-live\Scripts\python.exe main.py --transcript output/live_transcript.json

# ...or pull any stored conversation straight from Foundry (no local file needed)
.\.venv-live\Scripts\python.exe main.py --discussion <conversation-id>
.\.venv-live\Scripts\python.exe fetch_conversation.py     # list stored ids
```

## Status
| Step | File | Status |
|---|---|---|
| 1. Fetch transcript | `fetch_conversation.py` | ✅ Local file **and** Foundry stored-conversation API (`--discussion <id>`); `python fetch_conversation.py` lists stored ids |
| 2. Structure → JSON | `structure.py` + `schema_fill.py` | ✅ gpt-4o-1 → schema **v1.2.0**, strictly validated (jsonschema), dates/IDs/consent force-corrected in code |
| 3. JSON → .docx | `generate_docx.py` → `generate_brd.py` | ✅ Jithin's generator + `template/iConnect_BRD_Template.docx` (verified: 0 leftover tokens) |

## JSON contract (handshake with Jithin)
`brd_schema.json` = **Jithin's canonical v1.2.0** (delivered 17 Dec 2026).
The structuring prompt targets it; `schema_fill.py` normalises model output
(missing keys, enums, REQ/US/GAP IDs, dates) so validation always passes.

## Deliverables from Jithin (17 Dec 2026)
- `brd_schema.json` — canonical schema v1.2.0 ✅
- `generate_brd.py` — DOCX generator (`generate_brd(data_path, template_path, output_path, schema_path)`) ✅
- `template/iConnect_BRD_Template.docx` — branded template, 36 merge tokens + 21 table markers ✅
- `BRD_TEMPLATE_README.txt` — kept in `../iConnect_BRD_Template_Package/` ✅

## Still placeholders (waiting on Jithin — project root)
- `../prompt_v3.md` — voice-agent system prompt v3 (deploy to Foundry as version 3)
- `../question_bank.json` — role-based question bank structure
