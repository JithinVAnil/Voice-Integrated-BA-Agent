Title & Branding: Voice-Integrated_BA-Agent (Powered by i-Connectresources) and tagline ("Transforming Business Conversations into Actionable Requirements.").
Overview & Core Features: Autonomous AI Business Analyst, Voice-First Discussions, Mandatory Consent Gate, Multi-Role Stakeholder Classification, Project-Scoped Memory, Gap & Conflict Detection, and BRD Export.
Technology Stack: Next.js + TypeScript, Python + FastAPI, PostgreSQL + pgvector (SQLite for local dev), Microsoft Foundry, python-docx.
Quick Start (Local Setup):
Backend: cd backend → python -m venv .venv → .\.venv\Scripts\pip install -r requirements.txt → configure .env → .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
Frontend: cd frontend → npm install → npm run dev
Demo Data: Register on http://localhost:3000/login and click Load Demo Data (EMS) on the Dashboard.
Architecture & Planning Docs: Links to PROJECT_PLAN.md, ARCHITECTURE.md, DATABASE_DESIGN.md, DISCUSSION_WORKFLOW.md, and SECURITY_AND_CONSENT.md.
