# BRD Interview — Complete Answer Sheet

**How to use:** Pick ONE role for your session. The agent asks one question at a time and
skips what's already captured — you won't hear all 70. Scan → speak the answer in your own words.
"I don't know — please record it as an open item" is always a valid, correct answer.

**One project behind every answer (so the BRD stays consistent):**

> **Vendor Onboarding Automation — i-Connectresources (Operations)**
> Today: email + Excel onboarding, **14 business days** average, **30% returned** for errors,
> no audit trail. Internal audit finding (Sep 2026) demands remediation by **31 Mar 2027**.
> Target: **3 days**, **<5% rework**, full digital audit trail.
> In scope: registration form, document upload + auto-validation, approvals
> (Procurement → Finance → Compliance), notifications, status dashboard, audit log, reporting —
> HQ + Singapore & Dubai offices; 12 procurement officers, 5 finance approvers, 2 compliance users.
> Out of scope: contract management, payments/ERP replacement, supplier scoring, mobile app.
> Milestones: pilot **1 Apr 2027**, go-live **30 Jun 2027**. Budget cap **USD 150,000** (Phase 1).
> **Final BRD approval = Steering Committee (COO chairs) — never the participant.**

---

## Opening questions (4)

| # | Question | Say this |
|---|---|---|
| OPEN-01 | Name, title, dept, role | **Sponsor:** "I'm Rahul Verma, Head of Operations, and I'm the project sponsor." · **SME:** "I'm Priya Nair, Procurement Manager — the SME for vendor onboarding." · **BA:** "I'm Amit Shah, Business Analyst in the Business Analysis team." · **End user:** "I'm Neha Gupta, Senior Procurement Officer — I use this process daily." |
| OPEN-02 | Which role(s)? | "Participating as the [sponsor / subject matter expert / business analyst / end user]." (Add "…and end user" only if genuinely dual.) |
| OPEN-03 | What are you most familiar with? | **Sponsor:** "The vendor onboarding process and my operations team's work." · **SME:** "The procurement approval rules and the policy side." · **BA:** "Requirements documentation and traceability." · **EU:** "The day-to-day steps and the tracker I maintain." |
| OPEN-04 | Who else should we speak with? | "Priya Nair, procurement manager — she's the SME; Amit Shah, our business analyst; Neha Gupta, a procurement officer; plus the finance controller and the IT lead." |

---

## Sponsor set (SP-01…12) — voice of Rahul Verma, Head of Operations

| # | Question | Say this |
|---|---|---|
| SP-01 | Business problem driving this? | "Vendor onboarding runs on email and Excel — 14 days on average, 30% of applications returned for mistakes, and no audit trail. The September audit flagged it formally." |
| SP-02 | Why now? What if we don't? | "The audit requires remediation by 31 March 2027. If we don't act, the finding stays open, cycle time keeps rising with vendor growth, and we risk a follow-up audit escalation." |
| SP-03 | Main outcomes expected? | "Cut onboarding from 14 days to 3, get rework under 5%, give approvers a digital workflow, and give vendors self-service status — with a complete audit log." |
| SP-04 | How will you know it succeeded? | "Cycle time: baseline 14 days, target 3 days within six months of go-live. Rework: 30% down to under 5%. Measured monthly from workflow timestamps, reported by Operations." |
| SP-05 | Which units/locations/teams? | "HQ plus our Singapore and Dubai regional offices. Users: 12 procurement officers, 5 finance approvers, 2 compliance staff." |
| SP-06 | What's excluded? | "Contract lifecycle management, payments, ERP replacement, supplier performance scoring, and a mobile app — all phase two." |
| SP-07 | Deadlines and drivers? | "Pilot on 1 April 2027, driven by the audit remediation deadline of 31 March. Full go-live 30 June 2027." |
| SP-08 | Highest priority and why? | "Automated document validation and the approval workflow — that's where the 14 days actually go, so it kills the biggest delay first." |
| SP-09 | Budget/people/policy constraints? | "Phase 1 budget cap is USD 150,000. No new headcount — four IT staff contribute part-time. We must reuse corporate SSO, integrate with the legacy ERP, and retain vendor data seven years for audit." |
| SP-10 | Major risks? | "One: the legacy ERP vendor may delay API documentation — IT Lead verifies by 15 January, fallback is CSV export. Two: adoption by officers — mitigated by training and a two-week pilot. Three: migrating 2,400 dirty vendor records — a cleansing sprint first." |
| SP-11 | Who decides? Who approves the BRD? | "I own scope and priorities as sponsor. The Head of IT approves technical design. **Final BRD approval sits with the Steering Committee chaired by the COO — I cannot approve it alone.**" |
| SP-12 | Alignment with other initiatives? | "It sits in our 2026–2028 digital transformation program and the audit remediation program, and reuses the corporate SSO platform." |

---

## SME set (SME-01…12) — voice of Priya Nair, Procurement Manager

| # | Question | Say this |
|---|---|---|
| SME-01 | Walk through today's process | "The vendor emails documents, an officer creates an Excel row and checks completeness by hand, then it goes by email to me for policy check, then Finance for bank and tax, then Compliance for sanctions — and finally someone keys it into the ERP. Averages 14 days." |
| SME-02 | Who does what, what do they need? | "The officer collects and checks documents; I check against procurement policy; Finance verifies bank and tax certificates; Compliance runs sanctions screening. Handoffs are all email — that's the bottleneck." |
| SME-03 | Rules/policies/regulations? | "Dual approval above USD 10,000, tax certificate less than 90 days old, callback verification for any bank detail change, mandatory sanctions screening, and seven-year data retention." |
| SME-04 | Exceptions today? | "Missing documents get returned by email — that's 30% of cases. Urgent vendors get handled over chat and bypass the tracker entirely, which breaks our audit trail. A rejection means starting over." |
| SME-05 | Where are delays/errors? | "Chasing approvals over email, re-keying the same data three times, no visibility of where an application sits, and two versions of the tracker in conflict." |
| SME-06 | Future state? | "One portal: vendor submits once, documents validate automatically, approvals run in parallel, the ERP syncs automatically, and everyone sees live status." |
| SME-07 | What must it capture/validate/store? | "Registration number, tax ID, bank IBAN, contacts, certificates. It must validate formats and checksums, flag expired documents, store the application with its documents, and produce an immutable audit log." |
| SME-08 | Systems to exchange with? | "The legacy ERP vendor master, corporate SSO for login, email for notifications, and the external sanctions screening service." |
| SME-09 | Privacy/security/retention? | "Bank details encrypted and masked, role-based access so only Finance sees bank data, seven-year retention for audit, and every action logged with user and timestamp." |
| SME-10 | Workload to support? | "About 500 applications a month, peaking near 700, with 50 concurrent internal users — plus migrating 2,400 existing vendor records." |
| SME-11 | How do we know a function works? | "A submission with an invalid tax ID is rejected with a clear message; an approval pending over 24 hours escalates automatically; every action appears in the audit log." |
| SME-12 | What stays unchanged vs redesign? | "Sanctions screening rules and the USD 10,000 dual-approval threshold stay exactly as they are. The email handoffs and the Excel tracker get redesigned away." |

---

## BA set (BA-01…12) — voice of Amit Shah, Business Analyst

| # | Question | Say this |
|---|---|---|
| BA-01 | What's already recorded? | "The Business Case v1.2 from November 2026, audit finding A-2026-14, the current-state Visio process map, and vendor onboarding policy v3.1." |
| BA-02 | Known vs to discover? | "Known: workflow, approval thresholds, data fields. Still to discover: ERP API capabilities, preferred notification channels, and duplicate-cleansing rules." |
| BA-03 | How to classify requirements? | "Functional, non-functional, data, integration, and reporting — five categories." |
| BA-04 | Level of detail/format? | "Each requirement gets a unique REQ-xxx ID, one 'the system shall…' sentence, acceptance criteria, and a source reference back to the business case." |
| BA-05 | Prioritisation and who confirms? | "MoSCoW. I propose priorities, the sponsor confirms them, and the Steering Committee ratifies." |
| BA-06 | What makes a requirement complete? | "Measurable acceptance criteria plus a verification method — a test case ID or a demo — and a linked discussion reference." |
| BA-07 | Dependencies? | "ERP API documentation from the IT Lead, SSO readiness, the sanctions API contract, and data cleansing completed before migration." |
| BA-08 | Conflicting information? | "Yes — Compliance wants seven-year retention, IT wants two for storage cost. Record both as unresolved; the Compliance Officer confirms the agreed rule." |
| BA-09 | What needs clarification, who answers? | "ERP API availability → IT Lead. Retention period → Compliance Officer. Approval thresholds → Finance Controller. Cleansing rules → Procurement." |
| BA-10 | Traceability required? | "Every requirement links to its business case section, the discussion transcript reference, its user stories, and its test cases — plus a decision log for approvals." |
| BA-11 | User stories generated? | "Yes, only from confirmed requirements: standard 'As a / I want / So that' format with acceptance criteria, one to three per requirement, prioritised with it." |
| BA-12 | BRD review and sign-off? | "I draft, SME and Operations review for five days, sponsor reviews, then the Steering Committee signs off — evidence is the meeting minutes and signed approval page." |

---

## End User set (EU-01…12) — voice of Neha Gupta, Senior Procurement Officer

| # | Question | Say this |
|---|---|---|
| EU-01 | What are you trying to accomplish? | "Get a vendor approved quickly so purchase orders aren't blocked and production isn't waiting on a supplier." |
| EU-02 | Your steps today? | "I collect documents over email, fill the Excel tracker, chase approvers on chat, and once approved I re-key everything into the ERP myself." |
| EU-03 | What's difficult/frustrating? | "Chasing approvals with no idea where they sit, re-typing the same data three times, and finding out a vendor was rejected only days later." |
| EU-04 | Info you enter at each step? | "Company registration number, tax ID, bank details, contact persons, signed policy form, and the tax certificate — all re-entered at every handoff." |
| EU-05 | What should the new solution do easier? | "Let me submit once, validate documents automatically, see live status, and stop chasing people manually." |
| EU-06 | Different steps in different cases? | "Yes — vendors above USD 100,000 need an extra compliance check, and renewals where nothing changed use a fast-track with fewer documents." |
| EU-07 | Missing/incorrect info? | "Block submission with a clear inline error saying exactly what's wrong, and let me save as a draft so I don't lose my work." |
| EU-08 | Useful notifications? | "Email me on every status change — submitted, returned, approved — and remind an approver automatically after 24 hours." |
| EU-09 | Reports/history needed? | "My list of submitted vendors with status history, and an exportable audit trail when compliance asks." |
| EU-10 | Devices and accessibility? | "Office desktop and laptop, Chrome or Edge. Some colleagues need full keyboard navigation and screen-reader labels." |
| EU-11 | Restricted tasks/info? | "Yes — bank details only visible to Finance, and only designated approvers can approve. Officers like me can only edit our own drafts." |
| EU-12 | Confidence it works? | "Nothing pending older than three days, the monthly audit sample passes clean, and my team stops being asked for status updates all day." |

---

## Follow-up triggers (FU-01…13) — when the agent probes deeper, say:

| # | Trigger | Your answer |
|---|---|---|
| FU-01 | Vague objective | "Improve vendor onboarding: 14 days → 3 days, rework 30% → under 5%." |
| FU-02 | Missing measure | "Today 14 business days average; target 3 days within six months of go-live, measured monthly from workflow timestamps." |
| FU-03 | Unclear scope | "HQ plus Singapore and Dubai offices only — nothing else in Phase 1." |
| FU-04 | Unclear owner/approver | "I own scope as sponsor; final BRD approval belongs to the Steering Committee, not me." |
| FU-05 | Unclear timing | "Pilot 1 April 2027, driven by the 31 March audit deadline; go-live 30 June 2027." |
| FU-06 | Unexplained term | "'Automated validation' means the system checks tax ID checksum, IBAN format, and document expiry before submission." |
| FU-07 | Missing workflow detail | "The procurement manager reviews completeness; rejection returns to the vendor naming the exact missing items; dual approval above USD 10,000." |
| FU-08 | Missing exception handling | "Missing or invalid required field → block with a clear inline error, allow save-as-draft, tell the user what to fix." |
| FU-09 | Unclear data | "Legal name, registration number, tax ID, bank details, contacts, tax certificate — bank details visible only to Finance." |
| FU-10 | Contradictory answers | "Compliance says seven years, IT says two — record both; the Compliance Officer will confirm." |
| FU-11 | Unsupported assumption | "It's an assumption the ERP vendor provides API docs by January — IT Lead verifies by 15 January; fallback is CSV export." |
| FU-12 | Unclear acceptance | "Invalid tax ID → rejected with a specific error; corrected resubmission passes; test case proves it." |
| FU-13 | Multiple capabilities | "Yes, capture separately: create, edit draft, approve, export — each prioritised and tested on its own." |

---

## General prompts — quick replies

| Agent asks | Say |
|---|---|
| "Give me a specific example" | "A vendor missing their tax certificate gets returned within a day, naming exactly that document." |
| "Who is responsible?" | "The procurement officer owns the step; the procurement manager approves." |
| "When does this happen, how often?" | "Continuously — about 500 applications a month; approvals expected within 24 hours." |
| "What's needed first?" | "Registration number and a valid tax certificate before finance review." |
| "What if the condition isn't met?" | "Block with a clear error, allow save-as-draft, and state what's missing." |
| "Mandatory, preferred, or optional?" | "Sanctions screening and dual approval above 10k are mandatory; the dashboard is preferred." |
| "How today vs future?" | "Today: email and Excel with manual chasing; future: portal with parallel approvals and automatic ERP sync." |
| "How would we verify it?" | "A test case per acceptance criterion, plus a two-week pilot with five officers." |
| "Who can confirm this?" | "Priya Nair for process rules, the IT Lead for technical points, the Compliance Officer for retention." |

---

## Closing questions (5)

| # | Question | Say this |
|---|---|---|
| 1 | Anything important I didn't ask? | "The duplicate-cleansing rules for the 2,400 existing records — those still need defining with procurement." |
| 2 | Documents that could validate this? | "Yes: Business Case v1.2, audit finding A-2026-14, the Visio current-state map, and vendor onboarding policy v3.1." |
| 3 | Who else to speak with? | "Priya Nair the SME, the finance controller, the IT lead, and a couple of officers like Neha Gupta." |
| 4 | Let me summarise — anything wrong? | "That's accurate. One addition: record duplicate cleansing as an open item." |
| 5 | May I record this as your input? | "Yes — record my answers as input for the BRD with unresolved items clearly marked. And to be clear: this is **not** formal approval — that sits with the Steering Committee." |

---

### Three golden rules for the session
1. **Never claim approval** — say "pending Steering Committee" every time.
2. **"I don't know" is a good answer** — the agent records it as an open item with an owner.
3. **Keep answers to 1–3 sentences** — the agent asks focused follow-ups; let it.
