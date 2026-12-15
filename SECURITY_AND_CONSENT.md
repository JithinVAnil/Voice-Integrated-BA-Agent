# Security, Privacy, and Consent Architecture

## 1. Core Security & Privacy Mandates
1. **Zero Frontend Credentials:** Microsoft Foundry keys, Azure Managed Identity tokens, and database credentials must never exist in Next.js client bundles or `NEXT_PUBLIC_*` environment variables.
2. **Backend-Enforced Everything:** Consent, RBAC, project isolation, memory retrieval, and AI orchestration are enforced exclusively by the FastAPI backend.
3. **Strict Project Isolation:** Every API endpoint and database query validates that the authenticated user belongs to `project_id`.
4. **Private vs. Shared Separation:** Private Discussion transcripts are never exposed to other stakeholders.

## 2. Consent Management
- **Pre-Recording Gate:** Every Discussion starts in `PENDING_CONSENT`.
- **Backend Verification:**
  - The WebSocket endpoint (`/ws/discussions/{discussion_id}/voice`) and text turn endpoint (`POST /discussions/{id}/turns`) check `consent_records` before accepting audio or text.
  - If `consent_given` is `false` or missing, the backend rejects the request with `403 Forbidden`.
- **Consent Revocation:** A stakeholder can revoke consent, which immediately halts recording and marks the Discussion `ABORTED` (with audit logging).

## 3. Access Control (RBAC)
| Role | View Own Private Discussions | View Other Private Discussions | View Shared Project Knowledge | Confirm Own Extracted Reqs | Approve Baseline Decisions | View Audit Logs |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Project Sponsor** | Yes | No | Yes | Yes | Only if also `Decision Maker / Approver` | Yes (Project) |
| **Decision Maker / Approver** | Yes | No | Yes | Yes | **Yes** | Yes (Project) |
| **Project Owner** | Yes | No | Yes | Yes | No | No |
| **SME / End User / Tech / Other** | Yes | No | Yes | Yes | No | No |

*Note: Even Project Sponsors cannot read another stakeholder's raw private Discussion transcript. They see synthesized, confirmed/approved requirements and anonymized gap/contradiction flags.*

## 4. Audit Logging
All security-relevant and governance-relevant actions are written to `audit_logs` (append-only):
- `CONSENT_GRANTED` / `CONSENT_REVOKED`
- `STAKEHOLDER_IDENTIFIED` / `ROLE_CONFIRMED`
- `DISCUSSION_STARTED` / `DISCUSSION_COMPLETED`
- `REQUIREMENT_EXTRACTED` / `REQUIREMENT_CONFIRMED`
- `DECISION_APPROVED` / `DECISION_REJECTED`
- `DOCUMENT_GENERATED` (BRD / User Stories)
- `UNAUTHORIZED_ACCESS_ATTEMPT`
