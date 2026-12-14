# Memory Update and Retrieval Lifecycle

## 1. Three-Category Memory Architecture
1. **Participant Profiles (`project_stakeholders`, `stakeholder_roles`):** Stores project-specific identity and confirmed conversational roles.
2. **Shared Project Knowledge (`requirements`, `shared_knowledge_items`):** Stores `CONFIRMED` and `APPROVED` requirements, business rules, constraints, and decisions. `UNCONFIRMED` items are kept strictly separate.
3. **Private Discussion History (`discussion_turns`):** Stores raw conversation turns, strictly scoped to `(project_id, stakeholder_id)`.

## 2. Retrieval Lifecycle (`MemoryService.retrieve_context`)
1. **Permission Check:** Verifies active `ProjectMembership` for `(project_id, user_id)`.
2. **Project Isolation:** Every query filters by `project_id`.
3. **Relevance Filtering:** Queries only relevant items (via keyword/`pgvector` similarity + `limit`), never dumping the entire database.
4. **Epistemic Separation:** Returns `approved_knowledge`, `confirmed_knowledge`, and `unconfirmed_items` in distinct lists, excluding `SUPERSEDED` and `REJECTED` records.
5. **Privacy Enforcement:** Private Discussion history is filtered by `stakeholder_id` so one participant never sees another's raw transcripts.

## 3. Update & Supersede Lifecycle
- Outdated knowledge is never silently overwritten; `supersede_requirement` transitions the old record to `SUPERSEDED` and creates a new `UNCONFIRMED` record requiring stakeholder confirmation.
