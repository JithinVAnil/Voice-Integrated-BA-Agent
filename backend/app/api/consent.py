"""Mandatory Discussion consent workflow API endpoints."""

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.core import (
    AuditLog,
    ConsentRecord,
    Discussion,
    DiscussionTurn,
    ProjectMembership,
    ProjectStakeholder,
    User,
)
from app.schemas.consent import (
    ConsentDecisionRequest,
    ConsentNoticeResponse,
    ConsentRecordResponse,
    ConsentWithdrawRequest,
    DiscussionCreateRequest,
    DiscussionResponse,
    DiscussionTurnRequest,
)
from app.security.auth import get_current_user, require_project_access
from app.security.consent import require_active_consent
from app.utils.exceptions import AppException, ProjectIsolationException

router = APIRouter(prefix="/projects/{project_id}/discussions", tags=["Consent & Discussions"])

CURRENT_NOTICE_VERSION = "v1.0-2026-12"
CURRENT_NOTICE_TITLE = "Discussion Recording and Data Usage Notice"
CURRENT_NOTICE_BODY = (
    "This Discussion may be recorded and transcribed by the autonomous Business Analyst Agent. "
    "Opening this session or continuing to speak does not constitute consent. "
    "Your private Discussion transcript is kept separate from Shared Project Knowledge. "
    "Permission to record is separate from permission to share confirmed outputs across project "
    "members. You may decline now or withdraw consent later through an authorised request, "
    "subject to organisational retention and deletion policies."
)


def _log_consent_event(
    db: Session,
    project_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    event_type: str,
    entity_id: uuid.UUID,
    metadata: dict,
) -> None:
    db.add(
        AuditLog(
            project_id=project_id,
            actor_user_id=actor_user_id,
            event_type=event_type,
            entity_type="CONSENT_RECORD",
            entity_id=entity_id,
            metadata_json=metadata,
        )
    )


def _authorize_consent_access(
    membership: ProjectMembership,
    current_user: User,
    stakeholder: ProjectStakeholder,
) -> None:
    """Allow only the participating stakeholder's linked user or a project ADMIN."""
    is_admin = membership.app_permission == "ADMIN"
    is_owner = stakeholder.user_id is not None and stakeholder.user_id == current_user.id
    if not (is_admin or is_owner):
        raise ProjectIsolationException(
            "You are not authorised to view or manage this participant's consent record."
        )


@router.post(
    "",
    response_model=DiscussionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Initialize a Discussion in PENDING_CONSENT state",
)
def create_discussion(
    project_id: uuid.UUID,
    payload: DiscussionCreateRequest,
    _membership: ProjectMembership = Depends(require_project_access(("ADMIN", "MEMBER"))),
    db: Session = Depends(get_db),
) -> Discussion:
    """Create a Discussion session. Recording cannot start until consent is granted."""
    stakeholder = (
        db.query(ProjectStakeholder)
        .filter(
            ProjectStakeholder.id == payload.stakeholder_id,
            ProjectStakeholder.project_id == project_id,
        )
        .first()
    )
    if stakeholder is None:
        raise AppException(
            "Stakeholder not found in this project.",
            status.HTTP_404_NOT_FOUND,
            "STAKEHOLDER_NOT_FOUND",
        )

    discussion = Discussion(
        project_id=project_id,
        stakeholder_id=payload.stakeholder_id,
        mode=payload.mode,
        status="PENDING_CONSENT",
    )
    db.add(discussion)
    db.commit()
    db.refresh(discussion)
    return discussion


@router.get(
    "/{discussion_id}/consent/notice",
    response_model=ConsentNoticeResponse,
    summary="Get the approved Discussion Recording and Data Usage Notice",
)
def get_consent_notice(
    project_id: uuid.UUID,
    discussion_id: uuid.UUID,
    _membership: ProjectMembership = Depends(require_project_access(("ADMIN", "MEMBER", "VIEWER"))),
) -> ConsentNoticeResponse:
    """Return the current approved notice before requesting consent."""
    return ConsentNoticeResponse(
        notice_version=CURRENT_NOTICE_VERSION,
        title=CURRENT_NOTICE_TITLE,
        body=CURRENT_NOTICE_BODY,
    )


@router.post(
    "/{discussion_id}/consent",
    response_model=ConsentRecordResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit explicit affirmative or declined consent",
)
def submit_consent(
    project_id: uuid.UUID,
    discussion_id: uuid.UUID,
    payload: ConsentDecisionRequest,
    membership: ProjectMembership = Depends(require_project_access(("ADMIN", "MEMBER", "VIEWER"))),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ConsentRecord:
    """Record explicit consent. If declined, abort the recorded Discussion."""
    discussion = (
        db.query(Discussion)
        .filter(Discussion.id == discussion_id, Discussion.project_id == project_id)
        .first()
    )
    if discussion is None:
        raise AppException("Discussion not found.", status.HTTP_404_NOT_FOUND, "DISCUSSION_NOT_FOUND")

    stakeholder = (
        db.query(ProjectStakeholder)
        .filter(ProjectStakeholder.id == discussion.stakeholder_id)
        .first()
    )
    if stakeholder is None:
        raise AppException(
            "Stakeholder not found.", status.HTTP_404_NOT_FOUND, "STAKEHOLDER_NOT_FOUND"
        )
    _authorize_consent_access(membership, current_user, stakeholder)

    existing = (
        db.query(ConsentRecord).filter(ConsentRecord.discussion_id == discussion_id).first()
    )
    if existing is not None:
        raise AppException(
            "Consent decision has already been recorded for this Discussion.",
            status.HTTP_409_CONFLICT,
            "CONSENT_ALREADY_RECORDED",
        )

    record = ConsentRecord(
        project_id=project_id,
        discussion_id=discussion_id,
        stakeholder_id=discussion.stakeholder_id,
        consent_given=payload.consent_given,
        consent_text_version=payload.notice_version,
    )
    db.add(record)
    db.flush()

    if payload.consent_given:
        discussion.status = "IN_PROGRESS"
        discussion.started_at = datetime.now(timezone.utc)
        event_type = "CONSENT_GRANTED"
    else:
        discussion.status = "ABORTED"
        discussion.ended_at = datetime.now(timezone.utc)
        event_type = "CONSENT_DECLINED"

    _log_consent_event(
        db=db,
        project_id=project_id,
        actor_user_id=current_user.id,
        event_type=event_type,
        entity_id=record.id,
        metadata={
            "discussion_id": str(discussion_id),
            "stakeholder_id": str(discussion.stakeholder_id),
            "notice_version": payload.notice_version,
            "share_across_project_approved": payload.share_across_project_approved,
        },
    )
    db.commit()
    db.refresh(record)
    return record


@router.get(
    "/{discussion_id}/consent",
    response_model=ConsentRecordResponse,
    summary="View consent record (authorised access only)",
)
def get_consent_record(
    project_id: uuid.UUID,
    discussion_id: uuid.UUID,
    membership: ProjectMembership = Depends(require_project_access(("ADMIN", "MEMBER", "VIEWER"))),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ConsentRecord:
    """Return the consent record only to the participant or a project ADMIN."""
    record = (
        db.query(ConsentRecord)
        .filter(
            ConsentRecord.project_id == project_id,
            ConsentRecord.discussion_id == discussion_id,
        )
        .first()
    )
    if record is None:
        raise AppException("Consent record not found.", status.HTTP_404_NOT_FOUND, "NOT_FOUND")

    stakeholder = (
        db.query(ProjectStakeholder).filter(ProjectStakeholder.id == record.stakeholder_id).first()
    )
    if stakeholder is not None:
        _authorize_consent_access(membership, current_user, stakeholder)
    return record


@router.post(
    "/{discussion_id}/consent/withdraw",
    response_model=ConsentRecordResponse,
    summary="Withdraw previously granted consent",
)
def withdraw_consent(
    project_id: uuid.UUID,
    discussion_id: uuid.UUID,
    payload: ConsentWithdrawRequest,
    membership: ProjectMembership = Depends(require_project_access(("ADMIN", "MEMBER", "VIEWER"))),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ConsentRecord:
    """Withdraw consent, halt the Discussion, and log the withdrawal."""
    record = (
        db.query(ConsentRecord)
        .filter(
            ConsentRecord.project_id == project_id,
            ConsentRecord.discussion_id == discussion_id,
        )
        .first()
    )
    if record is None:
        raise AppException("Consent record not found.", status.HTTP_404_NOT_FOUND, "NOT_FOUND")

    stakeholder = (
        db.query(ProjectStakeholder).filter(ProjectStakeholder.id == record.stakeholder_id).first()
    )
    if stakeholder is not None:
        _authorize_consent_access(membership, current_user, stakeholder)

    if record.revoked_at is None:
        record.revoked_at = datetime.now(timezone.utc)

    discussion = db.query(Discussion).filter(Discussion.id == discussion_id).first()
    if discussion is not None:
        discussion.status = "ABORTED"
        discussion.ended_at = datetime.now(timezone.utc)

    _log_consent_event(
        db=db,
        project_id=project_id,
        actor_user_id=current_user.id,
        event_type="CONSENT_WITHDRAWN",
        entity_id=record.id,
        metadata={"discussion_id": str(discussion_id), "reason": payload.reason},
    )
    db.commit()
    db.refresh(record)
    return record


@router.post(
    "/{discussion_id}/turns",
    status_code=status.HTTP_201_CREATED,
    summary="Persist a Discussion turn (enforces active consent)",
)
def add_discussion_turn(
    project_id: uuid.UUID,
    discussion_id: uuid.UUID,
    payload: DiscussionTurnRequest,
    _membership: ProjectMembership = Depends(require_project_access(("ADMIN", "MEMBER"))),
    consent: ConsentRecord = Depends(require_active_consent),
    db: Session = Depends(get_db),
) -> dict:
    """Persist a transcript turn only if active, unrevoked consent is verified."""
    count = (
        db.query(DiscussionTurn).filter(DiscussionTurn.discussion_id == discussion_id).count()
    )
    turn = DiscussionTurn(
        project_id=project_id,
        discussion_id=discussion_id,
        stakeholder_id=consent.stakeholder_id,
        turn_index=count + 1,
        speaker=payload.speaker,
        content=payload.content,
    )
    db.add(turn)
    db.commit()
    db.refresh(turn)
    return {"id": str(turn.id), "turn_index": turn.turn_index}
