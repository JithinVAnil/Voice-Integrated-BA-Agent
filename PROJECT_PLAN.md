# Project Plan: Voice-Integrated Business Analyst Agent

## 1. Executive Summary
The **Voice-Integrated Business Analyst Agent** is an autonomous AI-powered platform designed to conduct end-to-end Business Analysis without a human Business Analyst (BA) in the loop. It engages multiple stakeholders per project through **voice and text Discussions**, autonomously identifies participants and their project-specific roles, extracts and validates functional/non-functional requirements, detects gaps and contradictions, maintains strict project-level memory isolation, and generates formal deliverables—including Business Requirements Documents (BRDs) and User Stories with Acceptance Criteria—subject to explicit stakeholder confirmation and authorized decision-maker approval.

## 2. Core Objectives
- **Autonomous BA Execution:** Replace manual BA facilitation with an AI agent capable of planning, conducting, analyzing, and synthesizing multi-stakeholder Discussions.
- **Multi-Modal Engagement:** Support both real-time voice Discussions (via Microsoft Foundry native voice agent capabilities, evaluated first) and asynchronous/synchronous text Discussions.
- **Strict Governance & Privacy:** Enforce explicit consent before every recorded Discussion, separate private participant Discussion history from shared project knowledge, and prevent unconfirmed or unapproved information from being treated as baseline requirements.
- **Role-Aware Intelligence:** Classify stakeholders into one or more roles (*Project Sponsor, Subject Matter Expert, End User, Project Owner, Technical Stakeholder, Decision Maker / Approver, Other Stakeholder*) through conversation and explicit confirmation—never assuming approval authority from job title alone.
- **Traceable Deliverables:** Generate structured `.docx` BRDs and User Stories/Acceptance Criteria with full traceability back to source Discussions, participants, and approval records.

## 3. Scope & Boundaries
### In Scope
- Multi-project workspace management with strict tenant/project data isolation.
- Stakeholder onboarding, autonomous participant identification, and role confirmation.
- Consent management for voice/text recording and transcription.
- Voice and text Discussion engine powered by Microsoft Foundry.
- Persistent project-level memory with PostgreSQL + `pgvector` retrieval.
- Requirement extraction (Functional, Non-Functional, Business Rules, Constraints).
- Automated gap, ambiguity, and contradiction detection.
- Stakeholder confirmation workflows and Decision Maker / Approver sign-off.
- Automated `.docx` BRD and User Story generation (`python-docx`).
- Comprehensive audit logging and Role-Based Access Control (RBAC).

### Out of Scope (Unless Explicitly Added Later)
- Human Business Analyst intervention or manual BA override workflows.
- Direct integration with external ALM/Jira/Azure DevOps boards (can be considered in future phases).
- Automated code generation or deployment of the target business system.

## 4. Technology Stack
| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Frontend** | Next.js + TypeScript | Web UI for Discussions, project dashboards, requirement review, and approval workflows. |
| **Backend** | Python + FastAPI | Core API, orchestration, consent enforcement, RBAC, memory retrieval, and Foundry integration. |
| **AI Platform** | Microsoft Foundry | LLM reasoning, autonomous BA agent orchestration, and native voice agent capabilities. |
| **Voice** | Microsoft Foundry Native Voice | Real-time speech-to-speech / voice agent capabilities (evaluated first; fallback documented in `ASSUMPTIONS_AND_RISKS.md`). |
| **Database** | PostgreSQL | Relational store for projects, users, discussions, requirements, approvals, and audit logs. |
| **Vector Retrieval** | PostgreSQL (`pgvector`) | Semantic search over project-scoped shared knowledge and authorized private history. |
| **Document Gen** | Python + `python-docx` | Programmatic generation of formatted BRDs and User Story documents. |
| **Version Control** | Git + GitHub | Source control, CI/CD, and collaborative development. |

## 5. Module Breakdown & Responsibilities
1. **Identity & Access Control Module (`auth`):** Manages authentication, JWT/session validation, project membership, and RBAC enforcement.
2. **Project Management Module (`projects`):** Handles project creation, configuration, isolation boundaries, and lifecycle states.
3. **Stakeholder & Role Module (`stakeholders`):** Tracks participants, autonomous identification, multi-role assignment, and confirmation status.
4. **Consent & Privacy Module (`consent`):** Enforces pre-recording consent capture, revocation, and data visibility rules (Private vs. Shared).
5. **Discussion Engine (`discussions`):** Orchestrates voice and text Discussions, manages turn-taking, role-specific questioning, and transcripts.
6. **Memory & Retrieval Module (`memory`):** Manages `pgvector` embeddings, project-scoped RAG, and strict separation between private Discussion history and shared project knowledge.
7. **Analysis & Validation Module (`analysis`):** Extracts requirements, business rules, constraints; runs gap/contradiction detection; tracks confirmation and approval states.
8. **Document Generation Module (`documents`):** Compiles approved/confirmed artifacts into `.docx` BRDs and User Stories using `python-docx`.
9. **Audit & Compliance Module (`audit`):** Records immutable audit trails for all consent, access, requirement state changes, and approvals.

## 6. Critical Terminology & Rules
- **Terminology:** Always use **"Discussion"** (never "Interview") in all user-facing UI, prompts, and documentation.
- **No Human BA:** The system must never require or assume a human BA.
- **No Fabrication:** The AI must never invent missing business information; it must flag gaps and ask stakeholders.
- **No Autonomous Approval:** The AI cannot approve business decisions; only confirmed *Decision Maker / Approver* stakeholders can.
- **Zero Credential Exposure:** Azure/Foundry credentials must remain strictly on the backend.
