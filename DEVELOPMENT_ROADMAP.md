# Development Roadmap

## Phase 1: Foundation, Database & Security Core
- Initialize Git + GitHub repository, Next.js + TypeScript frontend, and FastAPI backend.
- Provision PostgreSQL with `pgvector` and implement core schema migrations (Alembic).
- Implement authentication, project isolation middleware, RBAC, and immutable `audit_logs`.
- Build Project Management and Stakeholder/Role Management APIs + UI.

## Phase 2: Consent Gate & Text Discussion Engine
- Implement `consent_records` enforcement on the backend and Consent Modal in Next.js.
- Integrate Microsoft Foundry LLM APIs in the backend.
- Build the Text Discussion Engine: autonomous participant identification, role classification, role confirmation, and role-specific questioning.
- Implement Private Discussion History storage and `pgvector` indexing.

## Phase 3: Voice Integration (Foundry Native Voice First)
- Evaluate Microsoft Foundry native voice agent capabilities (latency, turn-taking, streaming protocol).
- Implement FastAPI WebSocket audio proxy (`/ws/discussions/{id}/voice`) with backend consent verification.
- Build Next.js microphone capture and audio playback UI.
- Persist real-time voice transcripts into `discussion_turns`.

## Phase 4: Analysis, Memory & Governance
- Implement Requirement Extraction (FR, NFR, Business Rules, Constraints) with traceability to `discussion_turns`.
- Implement Gap & Contradiction Detection across project-scoped requirements.
- Build Shared Project Knowledge promotion pipeline: `DRAFT_EXTRACTED` -> `STAKEHOLDER_CONFIRMED` -> `APPROVED` (Decision Maker / Approver only).

## Phase 5: Document Generation & Polish
- Implement `python-docx` generators for formal BRDs and User Stories + Acceptance Criteria.
- Build Document Viewer/Download UI and Audit Log Viewer.
- End-to-end testing, security hardening, and deployment readiness.
