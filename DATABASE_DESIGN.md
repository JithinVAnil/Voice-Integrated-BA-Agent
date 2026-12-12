# Database Design: Voice-Integrated Business Analyst Agent

## 1. Overview
The system uses **PostgreSQL** with the **`pgvector`** extension. All project-scoped tables carry a non-null `project_id` foreign key to enforce strict multi-project isolation.

## 2. Entity-Relationship Summary
- `users` 1---* `project_stakeholders` *---1 `projects`
- `project_stakeholders` 1---* `stakeholder_roles` (supports multiple roles per person per project)
- `projects` 1---* `discussions` *---1 `project_stakeholders`
- `discussions` 1---1 `consent_records` (mandatory before recording)
- `discussions` 1---* `discussion_turns` (private participant history)
- `projects` 1---* `requirements` (functional, non-functional, business rules, constraints)
- `requirements` *---* `discussion_turns` (via `requirement_sources` for traceability)
- `projects` 1---* `gaps_and_contradictions`
- `requirements` 1---* `confirmations_and_approvals`
- `projects` 1---* `memory_embeddings` (`pgvector`, partitioned by `visibility`: `PRIVATE` vs `SHARED`)
- `projects` 1---* `audit_logs` (append-only)

## 3. Core Tables & Columns

### `users`
- `id` (UUID, PK)
- `email` (VARCHAR, UNIQUE, NOT NULL)
- `full_name` (VARCHAR, NOT NULL)
- `auth_provider_id` (VARCHAR, UNIQUE)
- `created_at` (TIMESTAMPTZ)

### `projects`
- `id` (UUID, PK)
- `name` (VARCHAR, NOT NULL)
- `description` (TEXT)
- `status` (ENUM: `ACTIVE`, `ARCHIVED`, `COMPLETED`)
- `created_by` (UUID, FK -> `users.id`)
- `created_at` (TIMESTAMPTZ)

### `project_stakeholders`
- `id` (UUID, PK)
- `project_id` (UUID, FK -> `projects.id`, NOT NULL)
- `user_id` (UUID, FK -> `users.id`, NULLABLE until linked)
- `display_name` (VARCHAR, NOT NULL)
- `job_title` (VARCHAR, informational only—never grants approval authority)
- `identified_autonomously` (BOOLEAN, DEFAULT FALSE)
- `created_at` (TIMESTAMPTZ)

### `stakeholder_roles`
- `id` (UUID, PK)
- `stakeholder_id` (UUID, FK -> `project_stakeholders.id`, NOT NULL)
- `role` (ENUM: `PROJECT_SPONSOR`, `SUBJECT_MATTER_EXPERT`, `END_USER`, `PROJECT_OWNER`, `TECHNICAL_STAKEHOLDER`, `DECISION_MAKER_APPROVER`, `OTHER_STAKEHOLDER`)
- `is_confirmed` (BOOLEAN, DEFAULT FALSE)
- `confirmed_at` (TIMESTAMPTZ, NULLABLE)
- *(Unique constraint on `stakeholder_id, role`)*

### `discussions`
- `id` (UUID, PK)
- `project_id` (UUID, FK -> `projects.id`, NOT NULL)
- `stakeholder_id` (UUID, FK -> `project_stakeholders.id`, NOT NULL)
- `mode` (ENUM: `VOICE`, `TEXT`)
- `status` (ENUM: `PENDING_CONSENT`, `IN_PROGRESS`, `COMPLETED`, `ABORTED`)
- `started_at`, `ended_at` (TIMESTAMPTZ)

### `consent_records`
- `id` (UUID, PK)
- `discussion_id` (UUID, FK -> `discussions.id`, UNIQUE, NOT NULL)
- `stakeholder_id` (UUID, FK -> `project_stakeholders.id`, NOT NULL)
- `consent_given` (BOOLEAN, NOT NULL)
- `consent_text_version` (VARCHAR, NOT NULL)
- `consented_at` (TIMESTAMPTZ, NOT NULL)
- `revoked_at` (TIMESTAMPTZ, NULLABLE)

### `discussion_turns` (Private History)
- `id` (UUID, PK)
- `discussion_id` (UUID, FK -> `discussions.id`, NOT NULL)
- `project_id` (UUID, FK -> `projects.id`, NOT NULL)
- `speaker` (ENUM: `AI_AGENT`, `STAKEHOLDER`)
- `content` (TEXT, NOT NULL)
- `audio_storage_uri` (VARCHAR, NULLABLE, encrypted)
- `created_at` (TIMESTAMPTZ)

### `requirements`
- `id` (UUID, PK)
- `project_id` (UUID, FK -> `projects.id`, NOT NULL)
- `req_code` (VARCHAR, e.g., `FR-001`, `NFR-002`, `BR-001`)
- `category` (ENUM: `FUNCTIONAL`, `NON_FUNCTIONAL`, `BUSINESS_RULE`, `CONSTRAINT`)
- `title` (VARCHAR, NOT NULL)
- `description` (TEXT, NOT NULL)
- `acceptance_criteria` (JSONB)
- `status` (ENUM: `DRAFT_EXTRACTED`, `STAKEHOLDER_CONFIRMED`, `APPROVED`, `REJECTED`, `SUPERSEDED`)
- `created_at`, `updated_at` (TIMESTAMPTZ)

### `requirement_sources` (Traceability)
- `requirement_id` (UUID, FK -> `requirements.id`)
- `discussion_turn_id` (UUID, FK -> `discussion_turns.id`)
- `stakeholder_id` (UUID, FK -> `project_stakeholders.id`)

### `gaps_and_contradictions`
- `id` (UUID, PK)
- `project_id` (UUID, FK -> `projects.id`, NOT NULL)
- `type` (ENUM: `GAP`, `CONTRADICTION`, `AMBIGUITY`)
- `description` (TEXT, NOT NULL)
- `related_requirement_ids` (UUID[])
- `status` (ENUM: `OPEN`, `RESOLVED`, `DISMISSED`)
- `created_at` (TIMESTAMPTZ)

### `confirmations_and_approvals`
- `id` (UUID, PK)
- `project_id` (UUID, FK -> `projects.id`, NOT NULL)
- `requirement_id` (UUID, FK -> `requirements.id`, NOT NULL)
- `stakeholder_id` (UUID, FK -> `project_stakeholders.id`, NOT NULL)
- `action` (ENUM: `STAKEHOLDER_CONFIRMATION`, `DECISION_MAKER_APPROVAL`, `REJECTION`)
- `comments` (TEXT)
- `acted_at` (TIMESTAMPTZ, NOT NULL)

### `memory_embeddings` (`pgvector`)
- `id` (UUID, PK)
- `project_id` (UUID, FK -> `projects.id`, NOT NULL)
- `visibility` (ENUM: `PRIVATE`, `SHARED`)
- `owner_stakeholder_id` (UUID, NULLABLE — set when `visibility = PRIVATE`)
- `source_type` (ENUM: `DISCUSSION_TURN`, `REQUIREMENT`, `DECISION`)
- `source_id` (UUID, NOT NULL)
- `content_chunk` (TEXT, NOT NULL)
- `embedding` (VECTOR(1536), NOT NULL)
- `created_at` (TIMESTAMPTZ)

### `audit_logs`
- `id` (UUID, PK)
- `project_id` (UUID, FK -> `projects.id`, NULLABLE)
- `actor_user_id` (UUID, NULLABLE)
- `event_type` (VARCHAR, NOT NULL)
- `entity_type` (VARCHAR, NOT NULL)
- `entity_id` (UUID, NULLABLE)
- `metadata` (JSONB)
- `created_at` (TIMESTAMPTZ, NOT NULL)
