# Assumptions, Missing Information & Technical Risks

## 1. Missing Information (To Be Clarified Before Implementation)
1. **Authentication Provider:** Which identity provider will be used (e.g., Microsoft Entra ID / Azure AD, Auth0, NextAuth, or custom JWT)?
2. **Microsoft Foundry Access & Region:** Which Azure subscription, Foundry project endpoint, and model deployments (LLM + Native Voice + Embeddings) are provisioned?
3. **Audio Storage Policy:** Should raw voice audio recordings be persisted (e.g., in Azure Blob Storage) for compliance, or discarded immediately after transcription?
4. **BRD Template Format:** Is there an existing corporate `.docx` template/branding to follow for BRD and User Story exports?
5. **Deployment Target:** Where will the Next.js frontend, FastAPI backend, and PostgreSQL database be hosted (e.g., Azure Container Apps, App Service, Kubernetes)?

## 2. Explicit Assumptions
- **No Human BA:** All requirement gathering, synthesis, and gap detection are performed autonomously by the AI agent.
- **English Primary Language:** Initial voice and text Discussions assume English unless multilingual support is requested.
- **PostgreSQL `pgvector`:** Assumes PostgreSQL 15+ with the `pgvector` extension enabled.

## 3. Technical Risks & Mitigations
| Risk | Impact | Mitigation |
| :--- | :--- | :--- |
| **Foundry Native Voice Limitations** (latency, region availability, or protocol constraints) | High | Evaluate Foundry native voice first in Phase 3; if blocked, fall back to Azure Speech Services (STT/TTS) + Foundry LLM via the same FastAPI WebSocket proxy. |
| **Cross-Project or Private Data Leakage** | Critical | Enforce `project_id` and `visibility`/`owner_stakeholder_id` filters at the database repository layer and test with automated isolation suites. |
| **AI Hallucination / Inventing Requirements** | High | Use strict system prompts, structured JSON outputs, mandatory `requirement_sources` traceability links, and explicit `GAP` flagging. |
| **Unconfirmed Info Treated as Approved** | High | Enforce state machine (`DRAFT_EXTRACTED` -> `STAKEHOLDER_CONFIRMED` -> `APPROVED`) in backend; BRD baseline only includes `APPROVED` items (with `DRAFT`/`CONFIRMED` clearly labeled if exported early). |
