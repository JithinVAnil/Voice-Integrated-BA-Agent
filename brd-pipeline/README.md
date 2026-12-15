# BRD Pipeline (Foundry-only)

Turns a completed voice-agent conversation into a BRD `.docx`.

```
[Foundry stored conversation]
        │  1. fetch_conversation.py   (stub — needs Foundry transcript API)
        ▼
   raw transcript
        │  2. structure.py            (gpt-4o-1 → BRD JSON, schema = brd_schema.json)
        ▼
   BRD JSON
        │  3. generate_docx.py        (stub — Jithin's python-docx generator)
        ▼
   BRD_<project>.docx
```

## Setup
```powershell
cd brd-pipeline
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
Copy-Item ..\.env.example .env   # then edit values
az login   # required: auth uses DefaultAzureCredential
```

## Run
```powershell
.\.venv\Scripts\python.exe main.py --transcript sample_transcript.json
# once fetch_conversation works:
.\.venv\Scripts\python.exe main.py --discussion <discussion-id>
```

## Status / stubs
| Step | File | Status |
|---|---|---|
| 1. Fetch transcript | `fetch_conversation.py` | ⏳ STUB — needs Foundry stored-conversation API (Get code from agent) |
| 2. Structure → JSON | `structure.py` | 🔨 Works via gpt-4o-1; schema locked to `brd_schema.json` (draft until Jithin delivers final) |
| 3. JSON → .docx | `generate_docx.py` | ⏳ STUB — awaiting Jithin's docx generator signature + template placeholders |

## JSON contract (THE handshake with Jithin)
`brd_schema.json` is the draft contract. When Jithin delivers the final schema,
replace `brd_schema.json` and adjust `structure.py` prompt — nothing else changes.
