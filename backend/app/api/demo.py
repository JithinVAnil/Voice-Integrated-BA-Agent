"""Demo seed/reset and project-scoped requirements, gaps, and overview endpoints."""

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.core import (
    Discussion,
    GapOrConflict,
    ProjectMembership,
    ProjectStakeholder,
    Requirement,
    User,
)
from app.security.auth import get_current_user, require_project_access
from app.services.demo_seed import reset_demo_projects_for_user, seed_demo_project_for_user

router = APIRouter(tags=["Demo & Project Insights"])


@router.post("/demo/seed", status_code=status.HTTP_201_CREATED, summary="Seed EMS-2026-001 demo data")
def seed_demo(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Idempotently seed the Employee Management System demo project for the current user."""
    project = seed_demo_project_for_user(db, current_user.id)
    return {"project_id": str(project.id), "name": project.name, "is_demo": True}


@router.post("/demo/reset", summary="Reset only demo data for current user")
def reset_demo(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Delete only [DEMO] projects owned by the current user."""
    deleted = reset_demo_projects_for_user(db, current_user.id)
    return {"deleted_demo_projects": deleted}


@router.get("/projects/{project_id}/requirements", summary="List project requirements")
def list_project_requirements(
    project_id: uuid.UUID,
    _membership: ProjectMembership = Depends(require_project_access(("ADMIN", "MEMBER", "VIEWER"))),
    db: Session = Depends(get_db),
) -> list[dict]:
    """Return requirements scoped strictly to project_id."""
    reqs = (
        db.query(Requirement)
        .filter(Requirement.project_id == project_id)
        .order_by(Requirement.req_code.asc())
        .all()
    )
    return [
        {
            "id": str(r.id),
            "req_code": r.req_code,
            "info_type": r.info_type,
            "epistemic_status": r.epistemic_status,
            "title": r.title,
            "description": r.description,
            "priority": r.priority,
            "updated_at": r.updated_at.isoformat(),
        }
        for r in reqs
    ]


@router.get("/projects/{project_id}/gaps", summary="List project gaps and conflicts")
def list_project_gaps(
    project_id: uuid.UUID,
    _membership: ProjectMembership = Depends(require_project_access(("ADMIN", "MEMBER", "VIEWER"))),
    db: Session = Depends(get_db),
) -> list[dict]:
    """Return gaps and conflicts scoped strictly to project_id."""
    gaps = (
        db.query(GapOrConflict)
        .filter(GapOrConflict.project_id == project_id)
        .order_by(GapOrConflict.issue_code.asc())
        .all()
    )
    return [
        {
            "id": str(g.id),
            "issue_code": g.issue_code,
            "category": g.category,
            "description": g.description,
            "severity": g.severity,
            "clarification_question": g.clarification_question,
            "status": g.status,
            "affected_requirement_ids": g.affected_requirement_ids or [],
        }
        for g in gaps
    ]


@router.get("/projects/{project_id}/overview", summary="Get real project metrics")
def get_project_overview(
    project_id: uuid.UUID,
    _membership: ProjectMembership = Depends(require_project_access(("ADMIN", "MEMBER", "VIEWER"))),
    db: Session = Depends(get_db),
) -> dict:
    """Return live counts derived from PostgreSQL records for this project."""
    stakeholders = db.query(ProjectStakeholder).filter(ProjectStakeholder.project_id == project_id).count()
    discussions = db.query(Discussion).filter(Discussion.project_id == project_id).count()
    reqs = db.query(Requirement).filter(Requirement.project_id == project_id).all()
    approved = sum(1 for r in reqs if r.epistemic_status == "APPROVED")
    confirmed = sum(1 for r in reqs if r.epistemic_status == "CONFIRMED")
    unconfirmed = sum(1 for r in reqs if r.epistemic_status == "UNCONFIRMED")
    conflicting = sum(1 for r in reqs if r.epistemic_status == "CONFLICTING")
    return {
        "stakeholders": stakeholders,
        "discussions": discussions,
        "requirements_total": len(reqs),
        "approved": approved,
        "confirmed": confirmed,
        "unconfirmed": unconfirmed,
        "conflicting": conflicting,
    }
