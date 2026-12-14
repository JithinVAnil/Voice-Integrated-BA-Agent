"""Idempotent demo data seeder for Employee Management System (EMS-2026-001)."""

import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.core import (
    ConsentRecord,
    Discussion,
    DiscussionSummary,
    DiscussionTurn,
    GapOrConflict,
    Project,
    ProjectMembership,
    ProjectStakeholder,
    Requirement,
    StakeholderRole,
)

DEMO_PROJECT_NAME = "[DEMO] Employee Management System (EMS-2026-001)"
DEMO_PROJECT_DESC = (
    "[DEMO] Development of a centralized employee management platform to digitize HR operations, "
    "employee records, leave management, attendance tracking and approval workflows."
)


def seed_demo_project_for_user(db: Session, user_id: uuid.UUID) -> Project:
    """Idempotently seed the EMS-2026-001 demo project for the given user."""
    existing = (
        db.query(Project)
        .join(ProjectMembership, ProjectMembership.project_id == Project.id)
        .filter(
            Project.name == DEMO_PROJECT_NAME,
            ProjectMembership.user_id == user_id,
        )
        .first()
    )
    if existing is not None:
        return existing

    project = Project(
        name=DEMO_PROJECT_NAME,
        description=DEMO_PROJECT_DESC,
        status="ACTIVE",
        created_by=user_id,
    )
    db.add(project)
    db.flush()

    db.add(
        ProjectMembership(
            project_id=project.id,
            user_id=user_id,
            app_permission="ADMIN",
            membership_status="ACTIVE",
        )
    )

    # 1. Six Sample Stakeholders
    stakeholder_specs = [
        ("Sarah Johnson", "HR Director", [("PROJECT_SPONSOR", True), ("DECISION_MAKER_APPROVER", True)]),
        ("Michael Brown", "HR Manager", [("SUBJECT_MATTER_EXPERT", True), ("PROJECT_OWNER", True)]),
        ("Emily Davis", "HR Executive", [("SUBJECT_MATTER_EXPERT", True), ("END_USER", True)]),
        ("David Wilson", "IT Manager", [("TECHNICAL_STAKEHOLDER", True)]),
        ("James Miller", "Employee Representative", [("END_USER", True)]),
        ("Robert Taylor", "Operations Manager", [("OTHER_STAKEHOLDER", True)]),
    ]
    stakeholders: list[ProjectStakeholder] = []
    now = datetime.now(timezone.utc)
    for name, title, roles in stakeholder_specs:
        sh = ProjectStakeholder(
            project_id=project.id,
            user_id=None,
            display_name=f"{name} [DEMO]",
            job_title=title,
            department="Human Resources" if "HR" in title else "Operations & IT",
            identified_autonomously=True,
        )
        db.add(sh)
        db.flush()
        for role_name, confirmed in roles:
            db.add(
                StakeholderRole(
                    project_id=project.id,
                    stakeholder_id=sh.id,
                    role=role_name,
                    is_confirmed=confirmed,
                    confirmed_at=now if confirmed else None,
                )
            )
        stakeholders.append(sh)

    # 2. Eight Realistic Sample Discussions
    discussion_specs = [
        (
            stakeholders[0],
            "VOICE",
            "COMPLETED",
            "[DEMO] Business objectives & expected ROI for centralized EMS.",
            [
                ("AI_AGENT", "Welcome Sarah. What are the primary business objectives for the Employee Management System?"),
                ("STAKEHOLDER", "We need to eliminate spreadsheet-based HR tracking and reduce leave approval turnaround from 5 days to under 24 hours."),
            ],
        ),
        (
            stakeholders[1],
            "VOICE",
            "COMPLETED",
            "[DEMO] Current HR processes and operational bottlenecks.",
            [
                ("AI_AGENT", "Michael, can you walk me through the current leave and attendance workflow?"),
                ("STAKEHOLDER", "Currently employees email PDFs to HR, and managers lose track of pending approvals."),
            ],
        ),
        (
            stakeholders[2],
            "TEXT",
            "COMPLETED",
            "[DEMO] Employee record management and leave processing details.",
            [
                ("AI_AGENT", "Emily, what employee record fields and documents do you manage daily?"),
                ("STAKEHOLDER", "Personal profiles, ID proofs, offer letters, tax forms, and annual leave balances."),
            ],
        ),
        (
            stakeholders[3],
            "VOICE",
            "COMPLETED",
            "[DEMO] Security, SSO, and technical architecture constraints.",
            [
                ("AI_AGENT", "David, what security and integration constraints must EMS satisfy?"),
                ("STAKEHOLDER", "It must integrate with our corporate SSO, encrypt PII at rest, and maintain 99.9% uptime."),
            ],
        ),
        (
            stakeholders[4],
            "TEXT",
            "COMPLETED",
            "[DEMO] Employee self-service usability expectations.",
            [
                ("AI_AGENT", "James, what do employees expect from the self-service portal?"),
                ("STAKEHOLDER", "Mobile-friendly leave application, instant balance visibility, and email notifications."),
            ],
        ),
        (
            stakeholders[5],
            "VOICE",
            "COMPLETED",
            "[DEMO] Multi-level operational approval workflows.",
            [
                ("AI_AGENT", "Robert, how should shift and leave approvals work for Operations teams?"),
                ("STAKEHOLDER", "Line managers approve up to 3 days; anything longer requires Operations Manager sign-off."),
            ],
        ),
        (
            stakeholders[1],
            "TEXT",
            "IN_PROGRESS",
            "[DEMO] Follow-up Discussion on unresolved leave carry-over rules.",
            [
                ("AI_AGENT", "Michael, we flagged an open question on annual leave carry-over limits. Any update?"),
                ("STAKEHOLDER", "We are confirming with Finance whether 5 or 10 days can carry over."),
            ],
        ),
        (
            stakeholders[0],
            "VOICE",
            "COMPLETED",
            "[DEMO] Final clarification on audit logging and compliance.",
            [
                ("AI_AGENT", "Sarah, do we have final confirmation on audit retention for HR records?"),
                ("STAKEHOLDER", "Yes, retain all approval and profile change audit logs for 7 years."),
            ],
        ),
    ]

    for sh, mode, status_val, summary_txt, turns in discussion_specs:
        disc = Discussion(
            project_id=project.id,
            stakeholder_id=sh.id,
            mode=mode,
            status=status_val,
            started_at=now,
            ended_at=now if status_val == "COMPLETED" else None,
        )
        db.add(disc)
        db.flush()
        db.add(
            ConsentRecord(
                project_id=project.id,
                discussion_id=disc.id,
                stakeholder_id=sh.id,
                consent_given=True,
                consent_text_version="v1.0-DEMO",
            )
        )
        for idx, (spk, msg) in enumerate(turns, start=1):
            db.add(
                DiscussionTurn(
                    project_id=project.id,
                    discussion_id=disc.id,
                    stakeholder_id=sh.id,
                    turn_index=idx,
                    speaker=spk,
                    content=msg,
                )
            )
        db.add(
            DiscussionSummary(
                project_id=project.id,
                discussion_id=disc.id,
                stakeholder_id=sh.id,
                summary_text=summary_txt,
                visibility="PRIVATE",
            )
        )

    # 3. Fourteen Realistic Requirements (Functional & Non-Functional)
    req_specs = [
        ("FR-001", "FUNCTIONAL_REQ", "APPROVED", "HIGH", "Employee Profile Management", "Centralized CRUD for employee personal, job, and emergency contact records."),
        ("FR-002", "FUNCTIONAL_REQ", "APPROVED", "HIGH", "Employee Self-Service Portal", "Employees can view profiles, payslips, and leave balances."),
        ("FR-003", "FUNCTIONAL_REQ", "CONFIRMED", "HIGH", "Online Leave Application", "Employees submit leave requests with date range, type, and reason."),
        ("FR-004", "FUNCTIONAL_REQ", "CONFIRMED", "HIGH", "Leave Approval Workflow", "Multi-level routing to Line Manager and Operations Manager."),
        ("FR-005", "FUNCTIONAL_REQ", "UNCONFIRMED", "MEDIUM", "Attendance Tracking", "Daily check-in/check-out logging and timesheet export."),
        ("FR-006", "FUNCTIONAL_REQ", "CONFIRMED", "MEDIUM", "Employee Document Management", "Secure upload and categorization of ID proofs, contracts, and tax forms."),
        ("FR-007", "FUNCTIONAL_REQ", "APPROVED", "HIGH", "Role-Based Access Control", "Strict separation between Employee, Manager, HR, and Admin permissions."),
        ("FR-008", "FUNCTIONAL_REQ", "UNCONFIRMED", "MEDIUM", "HR Reporting Dashboard", "Headcount, attrition, and leave utilization analytics."),
        ("FR-009", "FUNCTIONAL_REQ", "CONFIRMED", "LOW", "Email Notifications", "Automated alerts for leave submission, approval, and rejection."),
        ("FR-010", "FUNCTIONAL_REQ", "UNCONFIRMED", "LOW", "Employee Record Search", "Fast search by name, department, or employee ID."),
        ("NFR-001", "NON_FUNCTIONAL_REQ", "APPROVED", "HIGH", "Secure Authentication (SSO)", "Corporate SSO integration with MFA enforcement."),
        ("NFR-002", "NON_FUNCTIONAL_REQ", "APPROVED", "HIGH", "Data Privacy & Encryption", "Encrypt PII at rest (AES-256) and in transit (TLS 1.3)."),
        ("NFR-003", "NON_FUNCTIONAL_REQ", "CONFLICTING", "HIGH", "Leave Approval SLA", "Conflicting targets: 24h vs 4h approval turnaround."),
        ("NFR-004", "NON_FUNCTIONAL_REQ", "CONFIRMED", "HIGH", "Application Availability", "99.9% uptime during business hours."),
    ]
    for code, itype, estatus, prio, title, desc in req_specs:
        db.add(
            Requirement(
                project_id=project.id,
                req_code=code,
                info_type=itype,
                epistemic_status=estatus,
                title=title,
                description=desc,
                priority=prio,
            )
        )

    # 4. Gaps & Conflicts
    db.add_all([
        GapOrConflict(
            project_id=project.id,
            issue_code="ISS-001",
            category="CONTRADICTORY_STATEMENTS",
            description="[DEMO] Conflicting leave approval SLA targets (24 hours vs 4 hours).",
            affected_requirement_ids=["NFR-003"],
            severity="HIGH",
            clarification_question="Can HR Director and Operations Manager confirm the binding SLA?",
            status="OPEN",
        ),
        GapOrConflict(
            project_id=project.id,
            issue_code="ISS-002",
            category="MISSING_BUSINESS_RULE",
            description="[DEMO] Annual leave carry-over limit (5 vs 10 days) is not yet confirmed.",
            affected_requirement_ids=["FR-003"],
            severity="MEDIUM",
            clarification_question="What is the maximum annual leave carry-over limit?",
            status="IN_PROGRESS",
        ),
    ])

    db.commit()
    db.refresh(project)
    return project


def reset_demo_projects_for_user(db: Session, user_id: uuid.UUID) -> int:
    """Safely delete ONLY [DEMO] projects owned by this user, leaving real data untouched."""
    demo_projects = (
        db.query(Project)
        .filter(Project.name == DEMO_PROJECT_NAME, Project.created_by == user_id)
        .all()
    )
    count = len(demo_projects)
    for p in demo_projects:
        db.delete(p)
    db.commit()
    return count
