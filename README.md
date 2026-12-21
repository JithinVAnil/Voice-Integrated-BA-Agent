# Voice-Integrated BA Agent

**Powered by i-Connectresources**  
*"Transforming Business Conversations into Actionable Requirements."*

---

## Overview & Core Features

- **Autonomous AI Business Analyst:** Conducts structured Business Analysis Discussions with stakeholders without requiring a human BA in the loop.
- **Voice-First & Text Discussions:** Supports real-time voice Discussions via Microsoft Foundry (`voice-to-requirements-agent`) as well as text-based Discussions.
- **Mandatory Consent Gate:** Enforces explicit stakeholder consent before recording or transcribing any Discussion.
- **Multi-Role Stakeholder Classification:** Identifies and confirms stakeholder roles (Project Sponsor, SME, End User, Project Owner, Technical Stakeholder, Decision Maker / Approver, Other Stakeholder).
- **Project-Scoped Memory:** Separates private Discussion history from shared project knowledge with strict project-level isolation.
- **Gap & Conflict Detection:** Automatically flags missing information, ambiguities, and contradictions across stakeholder inputs.
- **BRD Export Pipeline:** Structures completed voice/text transcripts into JSON and generates formatted `.docx` Business Requirements Documents (`brd-pipeline/`).

---

## Technology Stack

| Layer | Technology |
| :--- | :--- |
| **Frontend** | Next.js 15, React 19, TypeScript, Tailwind CSS |
| **Backend** | Python, FastAPI, SQLAlchemy, Alembic |
| **Database** | PostgreSQL + `pgvector` (SQLite supported for local dev/testing) |
| **AI & Voice Platform** | Microsoft Foundry (`gpt-realtime-2.1` voice, `gpt-5-1` structuring, `text-embedding-3-small`, `voice-to-requirements-agent`) |
| **BRD Pipeline** | Python, `openai`, `azure-identity`, `azure-ai-projects`, `python-docx` |

---

## Repository Structure

```text
Voice-Integrated-BA-Agent/
├── backend/              # FastAPI API server, auth, consent, discussions, Foundry integration
├── frontend/             # Next.js web application
├── brd-pipeline/         # Standalone Foundry transcript -> BRD JSON -> .docx pipeline & live voice client
├── Project_Status.xlsx   # Project milestone & status tracking workbook
├── .env.example          # Shared environment configuration template (with Azure Foundry settings)
└── *.md                  # Architecture, database, security, workflow, and roadmap docs
```

---

## Prerequisites

Before starting the project, ensure you have:

1. **Python 3.11+** (`python --version`)
2. **Node.js 18+ & npm** (`node --version`, `npm --version`)
3. **Azure CLI** (`az --version`) — required for `DefaultAzureCredential` authentication to Microsoft Foundry
4. **Database (choose one):**
   - **SQLite** (easiest for local development; configured in root `.env.example`)
   - **PostgreSQL 15+ with `pgvector` and `pgcrypto` extensions** (recommended for shared/production environments)

---

## Step-by-Step Guide to Start the Project

### Step 1: Clone the Repository and Switch to `azure-model`

```powershell
git clone https://github.com/JithinVAnil/Voice-Integrated-BA-Agent.git
cd Voice-Integrated-BA-Agent
git checkout azure-model
```

### Step 2: Authenticate with Azure (Microsoft Foundry)

All Foundry calls (backend agent & `brd-pipeline`) use `DefaultAzureCredential`. Sign in via Azure CLI:

```powershell
az login
```

---

### Step 3: Start the Backend API (FastAPI)

Open a terminal in the repository root and run:

1. **Navigate to `backend` and create a virtual environment:**
   ```powershell
   cd backend
   python -m venv .venv
   ```

2. **Install Python dependencies:**
   ```powershell
   .\.venv\Scripts\pip install -r requirements.txt
   ```
   *(Optional, if calling Microsoft Foundry directly from the backend `FoundryService`):*
   ```powershell
   .\.venv\Scripts\pip install azure-ai-projects azure-identity
   ```

3. **Configure environment variables (`backend\.env`):**
   - For **local SQLite** with pre-filled Foundry settings, copy the root `.env.example`:
     ```powershell
     Copy-Item ..\.env.example .env
     ```
   - Or for **PostgreSQL**, copy `backend\.env.example` and update `DATABASE_URL` and `SECRET_KEY`:
     ```powershell
     Copy-Item .env.example .env
     ```
   Review `.env` and ensure `SECRET_KEY`, `DATABASE_URL`, and `AZURE_FOUNDRY_*` values are set as needed.

4. **Initialize the database schema:**
   - **If using PostgreSQL (`pgvector` + `pgcrypto` enabled):**
     ```powershell
     .\.venv\Scripts\alembic upgrade head
     ```
   - **If using SQLite for local dev (`DATABASE_URL=sqlite:///./ba_agent.db`):**
     ```powershell
     .\.venv\Scripts\python.exe -c "from app.database.session import Base, engine; import app.models; Base.metadata.create_all(bind=engine)"
     ```

5. **Start the FastAPI server:**
   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
   ```
   - API base URL: `http://localhost:8000/api/v1`
   - Health check: `http://localhost:8000/api/v1/health`
   - Interactive Swagger docs: `http://localhost:8000/docs`

---

### Step 4: Start the Frontend Web App (Next.js)

Open a **second terminal** in the repository root and run:

1. **Navigate to `frontend` and configure environment variables:**
   ```powershell
   cd frontend
   Copy-Item .env.local.example .env.local
   ```
   *(Default `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1` connects to the FastAPI backend.)*

2. **Install dependencies:**
   ```powershell
   npm install
   ```

3. **Start the development server:**
   ```powershell
   npm run dev
   ```
   - Frontend URL: `http://localhost:3000`

---

### Step 5: Load Demo Data & Explore the App

1. Ensure both the **backend** (`http://localhost:8000`) and **frontend** (`http://localhost:3000`) are running.
2. Open `http://localhost:3000/login` in your browser and **register** a new account (or sign in).
3. On the **Dashboard**, click **Load Demo Data (EMS)** to seed the Employee Management System (`EMS-2026-001`) sample project with stakeholders, discussions, requirements, and gaps.

---

### Step 6: Run the BRD Pipeline (`brd-pipeline/`)

The `brd-pipeline` module converts a voice/text discussion transcript into structured BRD JSON and a `.docx` file using Microsoft Foundry (`gpt-5-1`).

Open a terminal in the repository root:

1. **Navigate to `brd-pipeline` and create a virtual environment:**
   ```powershell
   cd brd-pipeline
   python -m venv .venv
   .\.venv\Scripts\pip install -r requirements.txt
   ```

2. **Configure environment:**
   ```powershell
   Copy-Item ..\.env.example .env
   az login
   ```

3. **Run the pipeline on the included sample transcript:**
   ```powershell
   .\.venv\Scripts\python.exe main.py --transcript sample_transcript.json
   ```
   Generated files (`BRD_<Project>.json` and `BRD_<Project>.docx`) are written to `brd-pipeline\output\`.

4. **(Optional) Capture a Live Voice Session with Foundry:**
   ```powershell
   .\.venv\Scripts\pip install -r requirements-live.txt
   .\.venv\Scripts\python.exe live_session.py
   ```
   Speak into your microphone (use a headset to reduce echo), press `Ctrl+C` when finished to save `output\live_transcript.json`, then run:
   ```powershell
   .\.venv\Scripts\python.exe main.py --transcript output\live_transcript.json
   ```

See [brd-pipeline/README.md](brd-pipeline/README.md) for pipeline details and current stub status.

---

## Running Backend Tests

```powershell
cd backend
.\.venv\Scripts\pytest
```

---

## Project Tracking & Documentation

- **Status Workbook:** [Project_Status.xlsx](Project_Status.xlsx)
- **Planning & Architecture Docs:**
  - [PROJECT_PLAN.md](PROJECT_PLAN.md)
  - [ARCHITECTURE.md](ARCHITECTURE.md)
  - [DATABASE_DESIGN.md](DATABASE_DESIGN.md)
  - [DISCUSSION_WORKFLOW.md](DISCUSSION_WORKFLOW.md)
  - [SECURITY_AND_CONSENT.md](SECURITY_AND_CONSENT.md)
  - [MEMORY_LIFECYCLE.md](MEMORY_LIFECYCLE.md)
  - [DEVELOPMENT_ROADMAP.md](DEVELOPMENT_ROADMAP.md)
  - [TESTING_STRATEGY.md](TESTING_STRATEGY.md)
  - [ASSUMPTIONS_AND_RISKS.md](ASSUMPTIONS_AND_RISKS.md)
