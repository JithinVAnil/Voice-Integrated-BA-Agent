"""Automated tests for project memory isolation, privacy, and epistemic separation."""

import uuid

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.session import Base
from app.models.core import (
    Discussion,
    DiscussionTurn,
    Project,
    ProjectMembership,
    ProjectStakeholder,
    Requirement,
    User,
)
from app.services.memory_service import MemoryService
from app.utils.exceptions import ProjectIsolationException

test_engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture
def db() -> Session:
    Base.metadata.create_all(bind=test_engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=test_engine)


def test_cross_project_isolation_and_private_history_protection(db: Session) -> None:
    u1 = User(email="u1@example.com", full_name="User 1", password_hash="x")
    u2 = User(email="u2@example.com", full_name="User 2", password_hash="x")
    db.add_all([u1, u2])
    db.flush()

    p1 = Project(name="Project A", created_by=u1.id)
    p2 = Project(name="Project B", created_by=u2.id)
    db.add_all([p1, p2])
    db.flush()

    db.add_all([
        ProjectMembership(project_id=p1.id, user_id=u1.id, app_permission="ADMIN"),
        ProjectMembership(project_id=p1.id, user_id=u2.id, app_permission="MEMBER"),
        ProjectMembership(project_id=p2.id, user_id=u2.id, app_permission="ADMIN"),
    ])

    sh1 = ProjectStakeholder(project_id=p1.id, user_id=u1.id, display_name="U1")
    sh2 = ProjectStakeholder(project_id=p1.id, user_id=u2.id, display_name="U2")
    db.add_all([sh1, sh2])
    db.flush()

    d1 = Discussion(project_id=p1.id, stakeholder_id=sh1.id, mode="TEXT", status="IN_PROGRESS")
    d2 = Discussion(project_id=p1.id, stakeholder_id=sh2.id, mode="TEXT", status="IN_PROGRESS")
    db.add_all([d1, d2])
    db.flush()

    db.add_all([
        DiscussionTurn(
            project_id=p1.id,
            discussion_id=d1.id,
            stakeholder_id=sh1.id,
            turn_index=1,
            speaker="STAKEHOLDER",
            content="U1 private secret",
        ),
        DiscussionTurn(
            project_id=p1.id,
            discussion_id=d2.id,
            stakeholder_id=sh2.id,
            turn_index=1,
            speaker="STAKEHOLDER",
            content="U2 private secret",
        ),
    ])

    db.add_all([
        Requirement(
            project_id=p1.id,
            req_code="FR-1",
            info_type="FUNCTIONAL_REQ",
            epistemic_status="APPROVED",
            title="SSO Login",
            description="Support SSO",
        ),
        Requirement(
            project_id=p1.id,
            req_code="FR-2",
            info_type="FUNCTIONAL_REQ",
            epistemic_status="UNCONFIRMED",
            title="SSO Timeout",
            description="Draft timeout",
        ),
        Requirement(
            project_id=p2.id,
            req_code="FR-99",
            info_type="FUNCTIONAL_REQ",
            epistemic_status="APPROVED",
            title="Project B Secret",
            description="Should never leak to Project A",
        ),
    ])
    db.commit()

    service = MemoryService()
    ctx = service.retrieve_context(
        db=db, project_id=p1.id, user_id=u1.id, stakeholder_id=sh1.id, query="SSO"
    )

    # Cross-project isolation
    all_codes = [r.req_code for r in ctx.approved_knowledge + ctx.unconfirmed_items]
    assert "FR-99" not in all_codes
    assert [r.req_code for r in ctx.approved_knowledge] == ["FR-1"]
    assert [r.req_code for r in ctx.unconfirmed_items] == ["FR-2"]

    # Private history protection
    assert len(ctx.private_history) == 1
    assert ctx.private_history[0]["content"] == "U1 private secret"

    # Unauthorised project access raises ProjectIsolationException
    with pytest.raises(ProjectIsolationException):
        service.retrieve_context(
            db=db, project_id=p2.id, user_id=u1.id, stakeholder_id=sh1.id
        )


def test_supersede_requirement_excludes_outdated(db: Session) -> None:
    u1 = User(email="u1@example.com", full_name="User 1", password_hash="x")
    db.add(u1)
    db.flush()
    p1 = Project(name="Project A", created_by=u1.id)
    db.add(p1)
    db.flush()
    db.add(ProjectMembership(project_id=p1.id, user_id=u1.id, app_permission="ADMIN"))
    sh1 = ProjectStakeholder(project_id=p1.id, user_id=u1.id, display_name="U1")
    db.add(sh1)
    db.flush()

    old_req = Requirement(
        project_id=p1.id,
        req_code="FR-1",
        info_type="FUNCTIONAL_REQ",
        epistemic_status="APPROVED",
        title="Old SLA",
        description="24h SLA",
    )
    db.add(old_req)
    db.commit()

    service = MemoryService()
    service.supersede_requirement(
        db=db,
        project_id=p1.id,
        old_requirement_id=old_req.id,
        new_req_code="FR-2",
        new_title="New SLA",
        new_description="4h SLA",
    )

    ctx = service.retrieve_context(
        db=db, project_id=p1.id, user_id=u1.id, stakeholder_id=sh1.id
    )
    assert len(ctx.approved_knowledge) == 0
    assert [r.req_code for r in ctx.unconfirmed_items] == ["FR-2"]
