"""Discussion management endpoints (lifecycle, context, history, termination)."""

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.core import (
    ConsentRecord,
    Discussion,
    DiscussionSummary,
    DiscussionTurn,
    ProjectMembership,
    ProjectStakeholder,
    Requirement,
    StakeholderRole,
    User,
)
from app.schemas.discussion import (
    DiscussionDetailResponse,
    DiscussionSummaryRequest,
    DiscussionSummaryResponse,
    ParticipantIdentifyRequest,
    RoleConfirmationRequest,
)
from app.security.auth import get_current_user, require_project_access
from app.security.consent import require_active_consent
from app.utils.exceptions import AppException, ProjectIsolationException

router = APIRouter(prefix="/projects/{project_id}/discussions", tags=["Discussions"])


def _get_discussion_or_404(
    db: Session, project_id: uuid.UUID, discussion_id: uuid.UUID
) -> Discussion:
    discussion = (
        db.query(Discussion)
        .filter(Discussion.id == discussion_id, Discussion.project_id == project_id)
        .first()
    )
    if discussion is None:
        raise AppException("Discussion not found.", status.HTTP_404_NOT_FOUND, "DISCUSSION_NOT_FOUND")
    return discussion


def _authorize_private_history(
    db: Session,
    membership: ProjectMembership,
    current_user: User,
    stakeholder_id: uuid.UUID,
) -> None:
    """Private Discussion records are accessible only to the participant or project ADMIN."""
    if membership.app_permission == "ADMIN":
        return
    stakeholder = (
        db.query(ProjectStakeholder).filter(ProjectStakeholder.id == stakeholder_id).first()
    )
    if stakeholder is not None and stakeholder.user_id == current_user.id:
        return
    raise ProjectIsolationException("You are not authorised to view this private Discussion.")


@router.get("", response_model=list[DiscussionDetailResponse], summary="List Discussions")
def list_discussions(
    project_id: uuid.UUID,
    membership: ProjectMembership = Depends(require_project_access(("ADMIN", "MEMBER", "VIEWER"))),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Discussion]:
    """List Discussions. Non-ADMIN users only see their own Discussions."""
    query = db.query(Discussion).filter(Discussion.project_id == project_id)
    if membership.app_permission != "ADMIN":
        query = query.join(
            ProjectStakeholder, ProjectStakeholder.id == Discussion.stakeholder_id
        ).filter(ProjectStakeholder.user_id == current_user.id)
    return query.all()


@router.post(
    "/{discussion_id}/start",
    response_model=DiscussionDetailResponse,
    summary="Start a recorded Discussion (requires valid consent)",
)
def start_discussion(
    project_id: uuid.UUID,
    discussion_id: uuid.UUID,
    _membership: ProjectMembership = Depends(require_project_access(("ADMIN", "MEMBER"))),
    _consent: ConsentRecord = Depends(require_active_consent),
    db: Session = Depends(get_db),
) -> Discussion:
    """Transition a Discussion to IN_PROGRESS only after backend consent verification."""
    discussion = _get_discussion_or_404(db, project_id, discussion_id)
    if discussion.status == "ABORTED":
        raise AppException(
            "Cannot start an aborted Discussion.", status.HTTP_409_CONFLICT, "DISCUSSION_ABORTED"
        )
    discussion.status = "IN_PROGRESS"
    if discussion.started_at is None:
        discussion.started_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(discussion)
    return discussion


@router.post(
    "/{discussion_id}/identify-participant",
    summary="Identify or update participant profile during Discussion",
)
def identify_participant(
    project_id: uuid.UUID,
    discussion_id: uuid.UUID,
    payload: ParticipantIdentifyRequest,
    _membership: ProjectMembership = Depends(require_project_access(("ADMIN", "MEMBER"))),
    db: Session = Depends(get_db),
) -> dict:
    """Update participant identity for this project-scoped Discussion."""
    discussion = _get_discussion_or_404(db, project_id, discussion_id)
    stakeholder = (
        db.query(ProjectStakeholder)
        .filter(ProjectStakeholder.id == discussion.stakeholder_id)
        .first()
    )
    if stakeholder is None:
        raise AppException(
            "Stakeholder not found.", status.HTTP_404_NOT_FOUND, "STAKEHOLDER_NOT_FOUND"
        )
    stakeholder.display_name = payload.display_name.strip()
    if payload.job_title is not None:
        stakeholder.job_title = payload.job_title
    if payload.department is not None:
        stakeholder.department = payload.department
    stakeholder.identified_autonomously = True
    db.commit()
    return {"stakeholder_id": str(stakeholder.id), "display_name": stakeholder.display_name}


@router.post(
    "/{discussion_id}/confirm-roles",
    summary="Confirm conversational stakeholder roles for the participant",
)
def confirm_stakeholder_roles(
    project_id: uuid.UUID,
    discussion_id: uuid.UUID,
    payload: RoleConfirmationRequest,
    _membership: ProjectMembership = Depends(require_project_access(("ADMIN", "MEMBER"))),
    db: Session = Depends(get_db),
) -> dict:
    """Confirm one or more conversational roles for the Discussion participant."""
    discussion = _get_discussion_or_404(db, project_id, discussion_id)
    now = datetime.now(timezone.utc)
    confirmed: list[str] = []

    for role_name in payload.roles:
        existing = (
            db.query(StakeholderRole)
            .filter(
                StakeholderRole.stakeholder_id == discussion.stakeholder_id,
                StakeholderRole.role == role_name,
            )
            .first()
        )
        if existing is None:
            db.add(
                StakeholderRole(
                    project_id=project_id,
                    stakeholder_id=discussion.stakeholder_id,
                    role=role_name,
                    is_confirmed=True,
                    confirmed_at=now,
                )
            )
        else:
            existing.is_confirmed = True
            existing.confirmed_at = now
        confirmed.append(role_name)

    db.commit()
    return {"stakeholder_id": str(discussion.stakeholder_id), "confirmed_roles": confirmed}


@router.get(
    "/{discussion_id}/context",
    summary="Get project-scoped conversation context",
)
def get_discussion_context(
    project_id: uuid.UUID,
    discussion_id: uuid.UUID,
    membership: ProjectMembership = Depends(require_project_access(("ADMIN", "MEMBER", "VIEWER"))),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Return shared project knowledge and this participant's own private history."""
    discussion = _get_discussion_or_404(db, project_id, discussion_id)
    _authorize_private_history(db, membership, current_user, discussion.stakeholder_id)

    shared_reqs = (
        db.query(Requirement)
        .filter(
            Requirement.project_id == project_id,
            Requirement.epistemic_status.in_(("CONFIRMED", "APPROVED")),
        )
        .all()
    )
    private_turns = (
        db.query(DiscussionTurn)
        .filter(
            DiscussionTurn.project_id == project_id,
            DiscussionTurn.stakeholder_id == discussion.stakeholder_id,
        )
        .order_by(DiscussionTurn.created_at.asc())
        .all()
    )
    return {
        "project_id": str(project_id),
        "discussion_id": str(discussion_id),
        "shared_knowledge_count": len(shared_reqs),
        "private_turn_count": len(private_turns),
    }


@router.post(
    "/{discussion_id}/summary",
    response_model=DiscussionSummaryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Persist Discussion summary (private by default, requires consent)",
)
def save_discussion_summary(
    project_id: uuid.UUID,
    discussion_id: uuid.UUID,
    payload: DiscussionSummaryRequest,
    _membership: ProjectMembership = Depends(require_project_access(("ADMIN", "MEMBER"))),
    consent: ConsentRecord = Depends(require_active_consent),
    db: Session = Depends(get_db),
) -> DiscussionSummary:
    """Persist a private Discussion summary if active consent is verified."""
    summary = DiscussionSummary(
        project_id=project_id,
        discussion_id=discussion_id,
        stakeholder_id=consent.stakeholder_id,
        summary_text=payload.summary_text,
        visibility="PRIVATE",
    )
    db.add(summary)
    db.commit()
    db.refresh(summary)
    return summary


@router.get(
    "/{discussion_id}/history",
    summary="Get private Discussion transcript history",
)
def get_discussion_history(
    project_id: uuid.UUID,
    discussion_id: uuid.UUID,
    membership: ProjectMembership = Depends(require_project_access(("ADMIN", "MEMBER", "VIEWER"))),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Return private Discussion turns only to the participant or project ADMIN."""
    discussion = _get_discussion_or_404(db, project_id, discussion_id)
    _authorize_private_history(db, membership, current_user, discussion.stakeholder_id)

    turns = (
        db.query(DiscussionTurn)
        .filter(DiscussionTurn.discussion_id == discussion_id)
        .order_by(DiscussionTurn.turn_index.asc())
        .all()
    )
    return {
        "discussion_id": str(discussion_id),
        "status": discussion.status,
        "turns": [
            {"turn_index": t.turn_index, "speaker": t.speaker, "content": t.content}
            for t in turns
        ],
    }


@router.post(
    "/{discussion_id}/end",
    response_model=DiscussionDetailResponse,
    summary="Terminate a Discussion session",
)
def end_discussion(
    project_id: uuid.UUID,
    discussion_id: uuid.UUID,
    _membership: ProjectMembership = Depends(require_project_access(("ADMIN", "MEMBER"))),
    db: Session = Depends(get_db),
) -> Discussion:
    """Mark a Discussion as COMPLETED and record ended_at timestamp."""
    discussion = _get_discussion_or_404(db, project_id, discussion_id)
    discussion.status = "COMPLETED"
    discussion.ended_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(discussion)
    return discussion
