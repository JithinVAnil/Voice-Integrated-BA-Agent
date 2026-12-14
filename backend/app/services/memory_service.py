"""Permission-aware project memory and context retrieval service."""

import uuid
from dataclasses import dataclass, field
from datetime import datetime

from sqlalchemy.orm import Session

from app.models.core import (
    DiscussionTurn,
    ProjectMembership,
    ProjectStakeholder,
    Requirement,
    StakeholderRole,
)
from app.utils.exceptions import ProjectIsolationException


@dataclass
class ProvenanceItem:
    """A retrieved knowledge item with full provenance and epistemic status."""

    req_code: str
    info_type: str
    epistemic_status: str
    title: str
    description: str
    updated_at: datetime


@dataclass
class StructuredMemoryContext:
    """Structured, permission-filtered context for the Microsoft Foundry agent."""

    project_id: uuid.UUID
    participant_profile: dict
    approved_knowledge: list[ProvenanceItem] = field(default_factory=list)
    confirmed_knowledge: list[ProvenanceItem] = field(default_factory=list)
    unconfirmed_items: list[ProvenanceItem] = field(default_factory=list)
    private_history: list[dict] = field(default_factory=list)


class MemoryService:
    """Retrieves and updates project-scoped memory with strict privacy boundaries."""

    @staticmethod
    def _verify_project_membership(
        db: Session, project_id: uuid.UUID, user_id: uuid.UUID
    ) -> ProjectMembership:
        membership = (
            db.query(ProjectMembership)
            .filter(
                ProjectMembership.project_id == project_id,
                ProjectMembership.user_id == user_id,
                ProjectMembership.membership_status == "ACTIVE",
            )
            .first()
        )
        if membership is None:
            raise ProjectIsolationException("User is not an active member of this project.")
        return membership

    def retrieve_context(
        self,
        *,
        db: Session,
        project_id: uuid.UUID,
        user_id: uuid.UUID,
        stakeholder_id: uuid.UUID,
        query: str = "",
        limit: int = 10,
    ) -> StructuredMemoryContext:
        """Retrieve relevant, permission-filtered context across all 3 memory categories.

        - Never mixes data across projects.
        - Never exposes another stakeholder's private Discussion history.
        - Excludes SUPERSEDED and REJECTED items from active knowledge.
        """
        self._verify_project_membership(db, project_id, user_id)

        # 1. Participant Profile
        stakeholder = (
            db.query(ProjectStakeholder)
            .filter(
                ProjectStakeholder.id == stakeholder_id,
                ProjectStakeholder.project_id == project_id,
            )
            .first()
        )
        if stakeholder is None:
            raise ProjectIsolationException("Stakeholder does not belong to this project.")

        roles = (
            db.query(StakeholderRole)
            .filter(
                StakeholderRole.stakeholder_id == stakeholder_id,
                StakeholderRole.is_confirmed.is_(True),
            )
            .all()
        )
        profile = {
            "stakeholder_id": str(stakeholder.id),
            "display_name": stakeholder.display_name,
            "confirmed_roles": [r.role for r in roles],
        }

        # 2. Shared Project Knowledge (relevance-filtered, excluding SUPERSEDED/REJECTED)
        req_query = db.query(Requirement).filter(
            Requirement.project_id == project_id,
            Requirement.epistemic_status.notin_(("SUPERSEDED", "REJECTED")),
        )
        if query.strip():
            pattern = f"%{query.strip()}%"
            req_query = req_query.filter(
                Requirement.title.ilike(pattern) | Requirement.description.ilike(pattern)
            )
        reqs = req_query.order_by(Requirement.updated_at.desc()).limit(limit).all()

        approved: list[ProvenanceItem] = []
        confirmed: list[ProvenanceItem] = []
        unconfirmed: list[ProvenanceItem] = []

        for r in reqs:
            item = ProvenanceItem(
                req_code=r.req_code,
                info_type=r.info_type,
                epistemic_status=r.epistemic_status,
                title=r.title,
                description=r.description,
                updated_at=r.updated_at,
            )
            if r.epistemic_status == "APPROVED":
                approved.append(item)
            elif r.epistemic_status == "CONFIRMED":
                confirmed.append(item)
            else:
                unconfirmed.append(item)

        # 3. Private Discussion History (strictly scoped to this stakeholder_id)
        turns = (
            db.query(DiscussionTurn)
            .filter(
                DiscussionTurn.project_id == project_id,
                DiscussionTurn.stakeholder_id == stakeholder_id,
            )
            .order_by(DiscussionTurn.created_at.desc())
            .limit(limit)
            .all()
        )
        private_history = [
            {
                "discussion_id": str(t.discussion_id),
                "speaker": t.speaker,
                "content": t.content,
                "created_at": t.created_at.isoformat(),
            }
            for t in reversed(turns)
        ]

        return StructuredMemoryContext(
            project_id=project_id,
            participant_profile=profile,
            approved_knowledge=approved,
            confirmed_knowledge=confirmed,
            unconfirmed_items=unconfirmed,
            private_history=private_history,
        )

    def supersede_requirement(
        self,
        *,
        db: Session,
        project_id: uuid.UUID,
        old_requirement_id: uuid.UUID,
        new_req_code: str,
        new_title: str,
        new_description: str,
    ) -> Requirement:
        """Mark an outdated requirement as SUPERSEDED and create its replacement."""
        old_req = (
            db.query(Requirement)
            .filter(Requirement.id == old_requirement_id, Requirement.project_id == project_id)
            .first()
        )
        if old_req is None:
            raise ProjectIsolationException("Requirement not found in this project.")

        old_req.epistemic_status = "SUPERSEDED"
        new_req = Requirement(
            project_id=project_id,
            req_code=new_req_code,
            info_type=old_req.info_type,
            epistemic_status="UNCONFIRMED",
            title=new_title,
            description=new_description,
            priority=old_req.priority,
        )
        db.add(new_req)
        db.commit()
        db.refresh(new_req)
        return new_req
