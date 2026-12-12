# System Architecture: Voice-Integrated Business Analyst Agent

## 1. Architectural Principles
- **Backend-Controlled Security & AI:** The Next.js frontend is a thin, untrusted presentation layer. All consent checks, RBAC, memory retrieval, and Microsoft Foundry / Azure calls occur exclusively in the FastAPI backend.
- **Strict Project Isolation:** Every database query, vector search, and AI context window is scoped by `project_id`. Cross-project data leakage is structurally prevented.
- **Dual-Tier Memory Separation:** Private Discussion history (accessible only to the participant and authorized system processes) is strictly separated from Shared Project Knowledge (accessible to authorized project members after confirmation/approval).
- **Zero-Trust Voice & Text Pipeline:** No audio or transcript is persisted or processed for requirements without an active, verified consent record for that specific Discussion.

## 2. High-Level Architecture Diagram

```
+-------------------------------------------------------------------+
|                        Frontend (Next.js + TS)                    |
|  - Project Dashboard       - Voice/Text Discussion UI             |
|  - Consent Modal           - Requirement Review & Approval UI     |
|  - BRD / Story Viewer      - (NO Azure/Foundry Credentials)       |
+---------------------------------+---------------------------------+
                                  | HTTPS / REST / WebSockets (WSS)
                                  v
+-------------------------------------------------------------------+
|                     Backend API (Python + FastAPI)                |
|                                                                   |
|  +------------------+  +------------------+  +-----------------+  |
|  | Auth & RBAC      |  | Consent & Audit  |  | Project &       |  |
|  | Middleware       |  | Gatekeeper       |  | Stakeholder Mgr |  |
|  +------------------+  +------------------+  +-----------------+  |
|                                                                   |
|  +------------------+  +------------------+  +-----------------+  |
|  | Discussion       |  | Analysis &       |  | Document Gen    |  |
|  | Orchestrator     |  | Validation Eng.  |  | (python-docx)   |  |
|  +--------+---------+  +--------+---------+  +-----------------+  |
|           |                     |                                 |
|           +----------+----------+                                 |
|                      v                                            |
|  +-------------------------------------------------------------+  |
|  |           Memory & Retrieval Service (pgvector)             |  |
|  |  - Private Discussion Index  |  - Shared Knowledge Index    |  |
|  +-------------------------------------------------------------+  |
+----------------------+---------------------------------+----------+
                       |                                 |
                       v                                 v
+-----------------------------------+   +---------------------------+
|       Microsoft Foundry           |   |    PostgreSQL + pgvector  |
|  - Native Voice Agent (Evaluated) |   |  - Relational Tables      |
|  - LLM Reasoning & Extraction     |   |  - Vector Embeddings      |
|  - Embedding Generation           |   |  - Audit Logs             |
+-----------------------------------+   +---------------------------+
```

## 3. API Boundaries
All client-server communication flows through FastAPI under `/api/v1/`:
- `/api/v1/auth/*`: Authentication, session/token refresh, current user profile.
- `/api/v1/projects/*`: Project CRUD, member management, project-level settings.
- `/api/v1/projects/{project_id}/stakeholders/*`: Participant identification, role classification, role confirmation.
- `/api/v1/projects/{project_id}/discussions/*`: Create/join Discussion, submit explicit consent, text message turns, WebSocket endpoint `/ws/discussions/{discussion_id}/voice` for real-time voice streaming.
- `/api/v1/projects/{project_id}/requirements/*`: View extracted requirements, business rules, constraints, gaps/contradictions, submit stakeholder confirmations, and record Decision Maker approvals.
- `/api/v1/projects/{project_id}/documents/*`: Trigger BRD / User Story `.docx` generation and download artifacts.
- `/api/v1/projects/{project_id}/audit/*`: Read-only audit log access for authorized roles.

## 4. Microsoft Foundry Integration
- **Authentication:** Backend authenticates to Microsoft Foundry using Managed Identity (in Azure) or Service Principal / API Key stored in environment variables/Key Vault. Never exposed to Next.js.
- **Agent Orchestration:** The Discussion Orchestrator constructs system prompts dynamically using:
  1. Confirmed stakeholder roles for the current participant.
  2. Approved Shared Project Knowledge (retrieved via `pgvector`).
  3. The participant's own Private Discussion History (never other participants' private histories).
- **Structured Output:** Requirement extraction and gap/contradiction detection use structured JSON schemas enforced by Foundry LLM calls to ensure deterministic parsing into PostgreSQL.

## 5. Voice Architecture (Foundry Native Voice First)
1. **Evaluation Priority:** Microsoft Foundry's native voice agent capabilities (real-time speech-to-speech / WebRTC or WebSocket audio streaming) will be evaluated first.
2. **Proxy Pattern:** The Next.js client captures microphone audio and streams it over a secure WebSocket (`WSS`) to the FastAPI backend. The FastAPI backend proxies the audio stream to Microsoft Foundry's native voice endpoint.
3. **Why Proxy?**
   - Keeps Azure/Foundry credentials off the client.
   - Allows the backend to enforce **Consent Gatekeeping** (refusing to open/forward the stream if consent is not recorded).
   - Enables real-time transcript capture, PII/privacy filtering, and turn-by-turn persistence into PostgreSQL.

## 6. Project Memory Design
- **Two-Tier Vector & Relational Memory:**
  - **Tier 1: Private Discussion Memory:** Raw transcripts, audio metadata, and unconfirmed statements. Tagged with `project_id`, `discussion_id`, and `participant_id`. Only retrievable by the AI when speaking with that specific `participant_id` (or during isolated backend analysis that outputs anonymized/aggregated gap flags without leaking private quotes).
  - **Tier 2: Shared Project Knowledge:** Confirmed requirements, approved business rules, agreed constraints, and resolved decisions. Tagged with `project_id` and `status IN ('CONFIRMED', 'APPROVED')`. Retrievable across all Discussions within the same `project_id`.
- **No Cross-Project Leakage:** Every `pgvector` similarity query includes a mandatory `WHERE project_id = :project_id` filter enforced at the repository layer.
