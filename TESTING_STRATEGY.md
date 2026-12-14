# Testing Strategy

## 1. Unit Testing
- **Backend (`pytest`):** Test RBAC rules, consent gatekeeper logic, role-confirmation state transitions, requirement status state machine, and `python-docx` document generation.
- **Frontend (`Jest` / `React Testing Library`):** Test Consent Modal, Discussion UI states, and ensuring zero Azure/Foundry credentials appear in client code.

## 2. Integration & Isolation Testing
- **Project Isolation Tests:** Verify that queries and `pgvector` similarity searches for `Project A` never return records or embeddings from `Project B`.
- **Privacy Separation Tests:** Verify that `Stakeholder X` cannot retrieve `Stakeholder Y`'s `PRIVATE` Discussion turns or `PRIVATE` `memory_embeddings`.
- **Consent Enforcement Tests:** Attempt to send text turns or open voice WebSockets without a `consent_given = true` record and assert `403 Forbidden`.
- **Approval Authority Tests:** Verify that a user with a high-ranking `job_title` (e.g., "CTO") but without a confirmed `DECISION_MAKER_APPROVER` role cannot approve baseline decisions.

## 3. AI & Voice Evaluation Tests
- **Foundry Native Voice:** Measure end-to-end audio latency, interruption handling, and transcript accuracy.
- **Hallucination / No-Invention Tests:** Provide incomplete stakeholder inputs and assert the AI flags a `GAP` rather than inventing missing requirements.
- **Terminology Check:** Automated lint/test ensuring `"Interview"` never appears in user-facing strings (must be `"Discussion"`).
