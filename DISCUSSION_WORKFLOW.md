# Discussion Workflow: Voice-Integrated Business Analyst Agent

> **Terminology Rule:** All user-facing UI, prompts, and logs must use **"Discussion"**—never "Interview".

## 1. End-to-End Discussion Lifecycle

```
[1. Join / Initiate Discussion]
              |
              v
[2. Explicit Consent Gate] ---> (Declined) ---> [Abort / Text-Only Unrecorded Option*]
              | (Consented)
              v
[3. Autonomous Participant Identification & Role Classification]
              |
              v
[4. Role Confirmation by Participant]
              |
              v
[5. Role-Specific & Memory-Informed Questioning (Voice / Text)]
              |
              v
[6. Real-Time Extraction, Gap & Contradiction Detection]
              |
              v
[7. End-of-Discussion Summary & Stakeholder Confirmation]
```
*\*Note: If recording consent is declined, no audio/transcript is recorded.*

## 2. Step-by-Step Behavior

### Step 1: Initiation & Context Loading
- A stakeholder opens a Discussion (Voice or Text) within a specific `project_id`.
- The backend loads:
  - Approved/Confirmed **Shared Project Knowledge** for `project_id`.
  - Any open **Gaps & Contradictions** relevant to this stakeholder's roles.
  - This stakeholder's own **Private Discussion History** (never other stakeholders' private histories).

### Step 2: Explicit Consent Gate
- Before any microphone stream is opened or any message is recorded, the UI presents a clear consent prompt explaining:
  - That the Discussion will be recorded/transcribed.
  - How private Discussion history vs. shared project knowledge is handled.
- The backend requires a signed `consent_records` entry (`consent_given = true`) before transitioning the Discussion from `PENDING_CONSENT` to `IN_PROGRESS`.

### Step 3: Autonomous Participant Identification & Role Classification
- If the participant is new or unconfirmed, the AI agent introduces itself as the autonomous Business Analyst Agent and asks for their name, involvement in the project, and responsibilities.
- Based on the conversation, the AI classifies the participant into one or more of the 7 roles:
  - `Project Sponsor`
  - `Subject Matter Expert`
  - `End User`
  - `Project Owner`
  - `Technical Stakeholder`
  - `Decision Maker / Approver`
  - `Other Stakeholder`
- **Rule:** Job title alone (e.g., "VP of Engineering") never automatically grants `Decision Maker / Approver` authority.

### Step 4: Role Confirmation
- The AI explicitly states the identified role(s) and asks the participant to confirm them.
- Once confirmed, `stakeholder_roles.is_confirmed` is set to `true` and logged in `audit_logs`.

### Step 5: Role-Specific Questioning & Follow-Ups
The AI adapts its questioning strategy to the confirmed role(s):
- **Project Sponsor:** Business objectives, ROI, success metrics, budget/timeline constraints.
- **Subject Matter Expert:** Domain rules, edge cases, compliance, current workflows.
- **End User:** Daily pain points, usability needs, desired workflows.
- **Project Owner:** Prioritization, scope boundaries, release criteria.
- **Technical Stakeholder:** System constraints, integrations, NFRs (security, latency, scalability).
- **Decision Maker / Approver:** Conflict resolution, trade-offs, formal sign-off criteria.

### Step 6: Extraction, Gap & Contradiction Detection
- After the Discussion (or in near-real-time), the Analysis Engine extracts candidate `requirements` (`DRAFT_EXTRACTED`).
- It compares new candidates against existing `requirements` in the same `project_id` to flag:
  - **Gaps:** Missing NFRs, undefined error handling, unspecified actors.
  - **Contradictions:** Conflicting rules between two stakeholders (e.g., Role A says "24h SLA", Role B says "4h SLA").
- **Rule:** The AI never invents missing information; it creates a `gaps_and_contradictions` record to be asked in future Discussions.

### Step 7: Confirmation & Approval
- **Stakeholder Confirmation:** Participants review extracted requirements from their Discussions and mark them `STAKEHOLDER_CONFIRMED`.
- **Decision Maker Approval:** Only a confirmed `Decision Maker / Approver` can transition requirements to `APPROVED`, promoting them into the official **Shared Project Knowledge** and BRD baseline.
