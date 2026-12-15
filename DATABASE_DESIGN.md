# PostgreSQL Database Design: Voice-Integrated Business Analyst Agent

## 1. Design Principles & Project Isolation
- **Database Engine:** PostgreSQL 15+ with `pgvector` extension (`CREATE EXTENSION IF NOT EXISTS vector;`).
- **Strict Project Isolation:** Every project-scoped table includes a non-null `project_id` foreign key (`REFERENCES projects(id) ON DELETE CASCADE`). All repository queries, composite indexes, and `pgvector` similarity searches must filter by `project_id`.
- **Permission-Aware Access:** Private Discussion history (`discussion_turns`, `discussion_summaries` with `visibility = 'PRIVATE'`, and `memory_embeddings` with `visibility = 'PRIVATE'`) is strictly isolated by `owner_stakeholder_id`. Shared project knowledge (`shared_knowledge_items` and `memory_embeddings` with `visibility = 'SHARED'`) is accessible to authorized project members.
- **Information Epistemic State Distinction:** The schema explicitly separates:
  1. **Unconfirmed Information:** `requirements.epistemic_status = 'UNCONFIRMED'` (newly extracted from a Discussion, not yet verified by the stakeholder).
  2. **Confirmed Information:** `requirements.epistemic_status = 'CONFIRMED'` (verified by the participating stakeholder, but not yet baselined).
  3. **Approved Information:** `requirements.epistemic_status = 'APPROVED'` (formally approved by a confirmed `DECISION_MAKER_APPROVER` via `decisions_and_approvals`).
  4. **Assumptions:** `requirements.info_type = 'ASSUMPTION'` (explicitly flagged when a stakeholder or agent notes an unverified premise—never silently treated as a confirmed requirement).
  5. **Suggestions:** `requirements.info_type = 'SUGGESTION'` (AI or stakeholder recommendations that require explicit acceptance before becoming requirements).
  6. **Conflicting Information:** `pending_questions_and_conflicts` with `item_type = 'CONFLICT'` (and `requirements.epistemic_status = 'CONFLICTING'`) when two sources contradict each other.

---

## 2. Evaluation: Is PostgreSQL with `pgvector` Sufficient for v1?
**Conclusion: Yes, PostgreSQL with `pgvector` is sufficient and recommended for v1.**
- **Why it fits:**
  - **Strict Project & Privacy Filtering:** Metadata filtering (`WHERE project_id = $1 AND visibility = 'SHARED'` or `owner_stakeholder_id = $2`) executes in the same ACID transaction as relational joins, eliminating synchronization lag and cross-project leakage risks that arise with separate vector databases.
  - **Scale:** A single project's Discussions, requirements, and knowledge chunks typically range from hundreds to tens of thousands of vectors—well within `pgvector` HNSW/IVFFlat index performance (<10–20ms).
  - **Operational Simplicity:** One database to back up, migrate, secure, and audit.
- **When to reconsider:** Only if total vector volume exceeds tens of millions of embeddings across thousands of concurrent projects with sub-10ms global SLA requirements.

---

## 3. Complete Table Definitions

### 3.1 Users & Authentication
#### `users`
Stores authenticated platform accounts.
- `id` `UUID PRIMARY KEY DEFAULT gen_random_uuid()`
- `email` `VARCHAR(255) UNIQUE NOT NULL`
- `full_name` `VARCHAR(255) NOT NULL`
- `password_hash` `TEXT NULL` *(nullable for SSO/OAuth users)*
- `auth_provider` `VARCHAR(50) NOT NULL DEFAULT 'LOCAL'` *(e.g., `LOCAL`, `ENTRA_ID`, `OIDC`)*
- `auth_provider_subject` `VARCHAR(255) NULL`
- `is_active` `BOOLEAN NOT NULL DEFAULT TRUE`
- `created_at` `TIMESTAMPTZ NOT NULL DEFAULT NOW()`
- `updated_at` `TIMESTAMPTZ NOT NULL DEFAULT NOW()`
- **Constraints & Indexes:** `UNIQUE (auth_provider, auth_provider_subject)` where `auth_provider_subject IS NOT NULL`; `INDEX idx_users_email ON users(email)`.

#### `user_sessions`
Tracks active refresh/session tokens for backend-controlled auth.
- `id` `UUID PRIMARY KEY DEFAULT gen_random_uuid()`
- `user_id` `UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE`
- `token_hash` `VARCHAR(255) UNIQUE NOT NULL`
- `expires_at` `TIMESTAMPTZ NOT NULL`
- `revoked_at` `TIMESTAMPTZ NULL`
- `created_at` `TIMESTAMPTZ NOT NULL DEFAULT NOW()`
- **Indexes:** `INDEX idx_user_sessions_user ON user_sessions(user_id)`.

### 3.2 Projects & Memberships
#### `projects`
Top-level isolation boundary.
- `id` `UUID PRIMARY KEY DEFAULT gen_random_uuid()`
- `name` `VARCHAR(255) NOT NULL`
- `description` `TEXT NULL`
- `status` `VARCHAR(30) NOT NULL DEFAULT 'ACTIVE'` *(CHECK: `ACTIVE`, `ARCHIVED`, `COMPLETED`)*
- `created_by` `UUID NOT NULL REFERENCES users(id)`
- `created_at` `TIMESTAMPTZ NOT NULL DEFAULT NOW()`
- `updated_at` `TIMESTAMPTZ NOT NULL DEFAULT NOW()`

#### `project_memberships`
Controls which authenticated users can access a project.
- `id` `UUID PRIMARY KEY DEFAULT gen_random_uuid()`
- `project_id` `UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE`
- `user_id` `UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE`
- `membership_status` `VARCHAR(30) NOT NULL DEFAULT 'ACTIVE'` *(CHECK: `INVITED`, `ACTIVE`, `SUSPENDED`)*
- `joined_at` `TIMESTAMPTZ NOT NULL DEFAULT NOW()`
- **Constraints & Indexes:** `UNIQUE (project_id, user_id)`; `INDEX idx_pm_user ON project_memberships(user_id)`.

### 3.3 Project-Specific Stakeholder Profiles & Multiple Roles
#### `project_stakeholders`
Represents a participant within a specific project.
- `id` `UUID PRIMARY KEY DEFAULT gen_random_uuid()`
- `project_id` `UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE`
- `user_id` `UUID NULL REFERENCES users(id) ON DELETE SET NULL` *(nullable if identified autonomously before account linking)*
- `display_name` `VARCHAR(255) NOT NULL`
- `job_title` `VARCHAR(255) NULL` *(informational only; never grants approval authority)*
- `department` `VARCHAR(255) NULL`
- `identified_autonomously` `BOOLEAN NOT NULL DEFAULT FALSE`
- `created_at` `TIMESTAMPTZ NOT NULL DEFAULT NOW()`
- **Constraints & Indexes:** `INDEX idx_ps_project ON project_stakeholders(project_id)`; `INDEX idx_ps_user ON project_stakeholders(user_id)`.

#### `stakeholder_roles`
Supports multiple roles per stakeholder per project, with explicit confirmation.
- `id` `UUID PRIMARY KEY DEFAULT gen_random_uuid()`
- `project_id` `UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE`
- `stakeholder_id` `UUID NOT NULL REFERENCES project_stakeholders(id) ON DELETE CASCADE`
- `role` `VARCHAR(50) NOT NULL` *(CHECK: `PROJECT_SPONSOR`, `SUBJECT_MATTER_EXPERT`, `END_USER`, `PROJECT_OWNER`, `TECHNICAL_STAKEHOLDER`, `DECISION_MAKER_APPROVER`, `OTHER_STAKEHOLDER`)*
- `is_confirmed` `BOOLEAN NOT NULL DEFAULT FALSE`
- `confirmed_at` `TIMESTAMPTZ NULL`
- `created_at` `TIMESTAMPTZ NOT NULL DEFAULT NOW()`
- **Constraints & Indexes:** `UNIQUE (stakeholder_id, role)`; `INDEX idx_sr_project_role ON stakeholder_roles(project_id, role)`.

### 3.4 Discussions, Consent & Transcripts
#### `discussions`
Represents a single voice or text Discussion session.
- `id` `UUID PRIMARY KEY DEFAULT gen_random_uuid()`
- `project_id` `UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE`
- `stakeholder_id` `UUID NOT NULL REFERENCES project_stakeholders(id) ON DELETE CASCADE`
- `mode` `VARCHAR(20) NOT NULL` *(CHECK: `VOICE`, `TEXT`)*
- `status` `VARCHAR(30) NOT NULL DEFAULT 'PENDING_CONSENT'` *(CHECK: `PENDING_CONSENT`, `IN_PROGRESS`, `COMPLETED`, `ABORTED`)*
- `started_at` `TIMESTAMPTZ NULL`
- `ended_at` `TIMESTAMPTZ NULL`
- `created_at` `TIMESTAMPTZ NOT NULL DEFAULT NOW()`
- **Indexes:** `INDEX idx_disc_project_stakeholder ON discussions(project_id, stakeholder_id)`.

#### `consent_records`
Mandatory explicit consent before any recorded Discussion.
- `id` `UUID PRIMARY KEY DEFAULT gen_random_uuid()`
- `project_id` `UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE`
- `discussion_id` `UUID UNIQUE NOT NULL REFERENCES discussions(id) ON DELETE CASCADE`
- `stakeholder_id` `UUID NOT NULL REFERENCES project_stakeholders(id) ON DELETE CASCADE`
- `consent_given` `BOOLEAN NOT NULL`
- `consent_text_version` `VARCHAR(50) NOT NULL`
- `consented_at` `TIMESTAMPTZ NOT NULL DEFAULT NOW()`
- `revoked_at` `TIMESTAMPTZ NULL`
- **Indexes:** `INDEX idx_consent_discussion ON consent_records(discussion_id)`.

#### `discussion_turns` (Private Discussion History)
Stores individual turns/transcripts. Strictly private to `stakeholder_id` + system analysis.
- `id` `UUID PRIMARY KEY DEFAULT gen_random_uuid()`
- `project_id` `UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE`
- `discussion_id` `UUID NOT NULL REFERENCES discussions(id) ON DELETE CASCADE`
- `stakeholder_id` `UUID NOT NULL REFERENCES project_stakeholders(id) ON DELETE CASCADE`
- `turn_index` `INTEGER NOT NULL`
- `speaker` `VARCHAR(20) NOT NULL` *(CHECK: `AI_AGENT`, `STAKEHOLDER`)*
- `content` `TEXT NOT NULL`
- `audio_storage_uri` `TEXT NULL` *(encrypted blob reference, if retained)*
- `created_at` `TIMESTAMPTZ NOT NULL DEFAULT NOW()`
- **Constraints & Indexes:** `UNIQUE (discussion_id, turn_index)`; `INDEX idx_dt_project_stakeholder ON discussion_turns(project_id, stakeholder_id)`.

#### `discussion_summaries`
AI-generated summary of a Discussion, with explicit visibility control.
- `id` `UUID PRIMARY KEY DEFAULT gen_random_uuid()`
- `project_id` `UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE`
- `discussion_id` `UUID UNIQUE NOT NULL REFERENCES discussions(id) ON DELETE CASCADE`
- `stakeholder_id` `UUID NOT NULL REFERENCES project_stakeholders(id) ON DELETE CASCADE`
- `summary_text` `TEXT NOT NULL`
- `visibility` `VARCHAR(20) NOT NULL DEFAULT 'PRIVATE'` *(CHECK: `PRIVATE`, `SHARED_APPROVED`)*
- `created_at` `TIMESTAMPTZ NOT NULL DEFAULT NOW()`

### 3.5 Requirements, Provenance & Epistemic States
#### `requirements`
Captures functional/non-functional requirements, business rules, constraints, assumptions, and suggestions.
- `id` `UUID PRIMARY KEY DEFAULT gen_random_uuid()`
- `project_id` `UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE`
- `req_code` `VARCHAR(30) NOT NULL` *(e.g., `FR-001`, `NFR-002`, `BR-001`, `ASM-001`, `SUG-001`)*
- `info_type` `VARCHAR(30) NOT NULL` *(CHECK: `FUNCTIONAL_REQ`, `NON_FUNCTIONAL_REQ`, `BUSINESS_RULE`, `CONSTRAINT`, `ASSUMPTION`, `SUGGESTION`)*
- `epistemic_status` `VARCHAR(30) NOT NULL DEFAULT 'UNCONFIRMED'` *(CHECK: `UNCONFIRMED`, `CONFIRMED`, `APPROVED`, `CONFLICTING`, `REJECTED`, `SUPERSEDED`)*
- `title` `VARCHAR(255) NOT NULL`
- `description` `TEXT NOT NULL`
- `priority` `VARCHAR(20) NULL` *(CHECK: `MUST`, `SHOULD`, `COULD`, `WONT`)*
- `created_at` `TIMESTAMPTZ NOT NULL DEFAULT NOW()`
- `updated_at` `TIMESTAMPTZ NOT NULL DEFAULT NOW()`
- **Constraints & Indexes:** `UNIQUE (project_id, req_code)`; `INDEX idx_req_project_status ON requirements(project_id, epistemic_status, info_type)`.

#### `requirement_sources` (Source Provenance)
Links requirements back to exact Discussion turns and stakeholders.
- `id` `UUID PRIMARY KEY DEFAULT gen_random_uuid()`
- `project_id` `UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE`
- `requirement_id` `UUID NOT NULL REFERENCES requirements(id) ON DELETE CASCADE`
- `discussion_turn_id` `UUID NOT NULL REFERENCES discussion_turns(id) ON DELETE CASCADE`
- `stakeholder_id` `UUID NOT NULL REFERENCES project_stakeholders(id) ON DELETE CASCADE`
- `created_at` `TIMESTAMPTZ NOT NULL DEFAULT NOW()`
- **Constraints & Indexes:** `UNIQUE (requirement_id, discussion_turn_id)`; `INDEX idx_rs_req ON requirement_sources(requirement_id)`.

### 3.6 Shared Project Knowledge & Vector Memory
#### `shared_knowledge_items`
Curated, confirmed/approved project facts, glossary terms, and architectural decisions.
- `id` `UUID PRIMARY KEY DEFAULT gen_random_uuid()`
- `project_id` `UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE`
- `source_requirement_id` `UUID NULL REFERENCES requirements(id) ON DELETE SET NULL`
- `title` `VARCHAR(255) NOT NULL`
- `content` `TEXT NOT NULL`
- `approval_status` `VARCHAR(30) NOT NULL DEFAULT 'CONFIRMED'` *(CHECK: `CONFIRMED`, `APPROVED`, `ARCHIVED`)*
- `created_at` `TIMESTAMPTZ NOT NULL DEFAULT NOW()`
- **Indexes:** `INDEX idx_ski_project ON shared_knowledge_items(project_id, approval_status)`.

#### `memory_embeddings` (`pgvector`)
Unified vector store with strict `visibility` and `project_id` isolation.
- `id` `UUID PRIMARY KEY DEFAULT gen_random_uuid()`
- `project_id` `UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE`
- `visibility` `VARCHAR(20) NOT NULL` *(CHECK: `PRIVATE`, `SHARED`)*
- `owner_stakeholder_id` `UUID NULL REFERENCES project_stakeholders(id) ON DELETE CASCADE` *(MUST be NOT NULL when `visibility = 'PRIVATE'`)*
- `source_type` `VARCHAR(30) NOT NULL` *(CHECK: `DISCUSSION_TURN`, `SHARED_KNOWLEDGE`, `REQUIREMENT`)*
- `source_id` `UUID NOT NULL`
- `content_chunk` `TEXT NOT NULL`
- `embedding` `VECTOR(1536) NOT NULL`
- `created_at` `TIMESTAMPTZ NOT NULL DEFAULT NOW()`
- **Constraints & Indexes:**
  - `CHECK ((visibility = 'PRIVATE' AND owner_stakeholder_id IS NOT NULL) OR (visibility = 'SHARED' AND owner_stakeholder_id IS NULL))`
  - `INDEX idx_me_project_vis ON memory_embeddings(project_id, visibility, owner_stakeholder_id)`
  - `CREATE INDEX idx_me_hnsw ON memory_embeddings USING hnsw (embedding vector_cosine_ops);`

### 3.7 Decisions, Approvals, Pending Questions & Conflicts
#### `decisions_and_approvals`
Records stakeholder confirmations and formal Decision Maker approvals.
- `id` `UUID PRIMARY KEY DEFAULT gen_random_uuid()`
- `project_id` `UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE`
- `requirement_id` `UUID NOT NULL REFERENCES requirements(id) ON DELETE CASCADE`
- `stakeholder_id` `UUID NOT NULL REFERENCES project_stakeholders(id) ON DELETE CASCADE`
- `action` `VARCHAR(40) NOT NULL` *(CHECK: `STAKEHOLDER_CONFIRMATION`, `DECISION_MAKER_APPROVAL`, `REJECTION`)*
- `comments` `TEXT NULL`
- `acted_at` `TIMESTAMPTZ NOT NULL DEFAULT NOW()`
- **Indexes:** `INDEX idx_da_project_req ON decisions_and_approvals(project_id, requirement_id)`.

#### `pending_questions_and_conflicts`
Tracks open gaps, ambiguities, and conflicting statements to be resolved in future Discussions.
- `id` `UUID PRIMARY KEY DEFAULT gen_random_uuid()`
- `project_id` `UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE`
- `item_type` `VARCHAR(20) NOT NULL` *(CHECK: `PENDING_QUESTION`, `GAP`, `CONFLICT`)*
- `description` `TEXT NOT NULL`
- `target_role` `VARCHAR(50) NULL` *(suggested stakeholder role to ask)*
- `related_requirement_ids` `UUID[] NULL`
- `status` `VARCHAR(20) NOT NULL DEFAULT 'OPEN'` *(CHECK: `OPEN`, `RESOLVED`, `DISMISSED`)*
- `resolution_notes` `TEXT NULL`
- `created_at` `TIMESTAMPTZ NOT NULL DEFAULT NOW()`
- `resolved_at` `TIMESTAMPTZ NULL`
- **Indexes:** `INDEX idx_pqc_project_status ON pending_questions_and_conflicts(project_id, status)`.

### 3.8 User Stories & Acceptance Criteria
#### `user_stories`
Derived from confirmed/approved requirements.
- `id` `UUID PRIMARY KEY DEFAULT gen_random_uuid()`
- `project_id` `UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE`
- `requirement_id` `UUID NOT NULL REFERENCES requirements(id) ON DELETE CASCADE`
- `story_code` `VARCHAR(30) NOT NULL` *(e.g., `US-001`)*
- `as_a` `VARCHAR(255) NOT NULL`
- `i_want` `TEXT NOT NULL`
- `so_that` `TEXT NOT NULL`
- `status` `VARCHAR(30) NOT NULL DEFAULT 'DRAFT'` *(CHECK: `DRAFT`, `CONFIRMED`, `APPROVED`)*
- `created_at` `TIMESTAMPTZ NOT NULL DEFAULT NOW()`
- **Constraints & Indexes:** `UNIQUE (project_id, story_code)`.

#### `acceptance_criteria`
- `id` `UUID PRIMARY KEY DEFAULT gen_random_uuid()`
- `project_id` `UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE`
- `user_story_id` `UUID NOT NULL REFERENCES user_stories(id) ON DELETE CASCADE`
- `criterion_index` `INTEGER NOT NULL`
- `given_when_then` `TEXT NOT NULL`
- **Constraints:** `UNIQUE (user_story_id, criterion_index)`.

### 3.9 Audit Logs
#### `audit_logs`
Append-only, immutable governance and security log.
- `id` `UUID PRIMARY KEY DEFAULT gen_random_uuid()`
- `project_id` `UUID NULL REFERENCES projects(id) ON DELETE SET NULL`
- `actor_user_id` `UUID NULL REFERENCES users(id) ON DELETE SET NULL`
- `event_type` `VARCHAR(100) NOT NULL`
- `entity_type` `VARCHAR(50) NOT NULL`
- `entity_id` `UUID NULL`
- `metadata` `JSONB NULL`
- `created_at` `TIMESTAMPTZ NOT NULL DEFAULT NOW()`
- **Indexes:** `INDEX idx_audit_project_time ON audit_logs(project_id, created_at DESC)`.

---

## 4. Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    users ||--o{ user_sessions : has
    users ||--o{ project_memberships : joins
    projects ||--o{ project_memberships : has
    projects ||--o{ project_stakeholders : has
    users ||--o{ project_stakeholders : linked_to
    project_stakeholders ||--o{ stakeholder_roles : holds

    projects ||--o{ discussions : contains
    project_stakeholders ||--o{ discussions : participates_in
    discussions ||--|| consent_records : requires
    discussions ||--o{ discussion_turns : records
    discussions ||--|| discussion_summaries : summarizes

    projects ||--o{ requirements : defines
    requirements ||--o{ requirement_sources : traced_by
    discussion_turns ||--o{ requirement_sources : evidences
    requirements ||--o{ decisions_and_approvals : governed_by
    requirements ||--o{ user_stories : decomposes_into
    user_stories ||--o{ acceptance_criteria : verified_by

    projects ||--o{ shared_knowledge_items : stores
    projects ||--o{ memory_embeddings : indexes
    projects ||--o{ pending_questions_and_conflicts : tracks
    projects ||--o{ audit_logs : logs
```

---

## 5. Database Migration Plan
1. **Tooling:** Use **Alembic** (SQLAlchemy) in the FastAPI backend for versioned, reversible schema migrations.
2. **Migration Sequence:**
   - **Migration `001_init_extensions_and_auth`:** Enable `pgcrypto` / `pgvector`; create `users`, `user_sessions`, `projects`, `project_memberships`.
   - **Migration `002_stakeholders_and_roles`:** Create `project_stakeholders` and `stakeholder_roles`.
   - **Migration `003_discussions_and_consent`:** Create `discussions`, `consent_records`, `discussion_turns`, `discussion_summaries`.
   - **Migration `004_requirements_and_governance`:** Create `requirements`, `requirement_sources`, `decisions_and_approvals`, `pending_questions_and_conflicts`, `user_stories`, `acceptance_criteria`.
   - **Migration `005_knowledge_and_vectors`:** Create `shared_knowledge_items`, `memory_embeddings`, and HNSW vector index.
   - **Migration `006_audit_logs`:** Create `audit_logs` and revoke `UPDATE`/`DELETE` privileges on `audit_logs` from the application DB role.
3. **Zero-Downtime Practices:** Add new columns as nullable first, backfill, then apply `NOT NULL` constraints; create indexes `CONCURRENTLY` in production.

---

## 6. Data Retention Considerations
- **Consent & Audit Logs:** `consent_records` and `audit_logs` are immutable and retained for the full lifecycle of the project plus any statutory compliance period (e.g., 7 years) even if a project is archived.
- **Voice Audio Recordings:** If raw audio is stored (`audio_storage_uri`), apply a configurable retention policy (e.g., auto-delete raw audio 30 days after Discussion completion and stakeholder confirmation, retaining only the text transcript).
- **Consent Revocation / Right to Erasure:** If a stakeholder revokes consent or requests deletion of private data, `discussion_turns`, `memory_embeddings` (`visibility = 'PRIVATE'`), and `audio_storage_uri` for that stakeholder are purged, while anonymized `audit_logs` and already-approved `shared_knowledge_items` (which contain no private quotes) are retained for project integrity.
- **Archived Projects:** Projects marked `ARCHIVED` are excluded from active queries and can be cold-stored or purged after a defined retention window.
