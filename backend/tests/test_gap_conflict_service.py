"""Automated tests for neutral gap and conflict detection."""

import uuid

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.session import Base
from app.models.core import Project, Requirement, User
from app.services.analysis_service import ExtractedItem
from app.services.gap_conflict_service import GapConflictService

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


def test_neutral_conflict_detection_and_status_lifecycle(db: Session) -> None:
    u = User(email="ba@example.com", full_name="User", password_hash="x")
    db.add(u)
    db.flush()
    p = Project(name="HRMS", created_by=u.id)
    db.add(p)
    db.flush()

    existing = Requirement(
        project_id=p.id,
        req_code="NFR-001",
        info_type="NON_FUNCTIONAL_REQ",
        epistemic_status="APPROVED",
        title="Payroll SLA",
        description="Payroll must run within 24 hours.",
    )
    db.add(existing)
    db.commit()

    items = [
        ExtractedItem(
            req_code="FR-001",
            info_type="FUNCTIONAL_REQ",
            title="Payroll SLA",
            description="Payroll must run within 2 hours.",
            source_stakeholder_id=uuid.uuid4(),
            source_discussion_id=uuid.uuid4(),
            business_justification="Faster payout",
            acceptance_criteria=["Runs in 2h"],
        )
    ]

    service = GapConflictService()
    issues = service.detect_and_persist(
        db=db, project_id=p.id, items=items, existing_requirements=[existing]
    )
    categories = {i.category for i in issues}
    assert "CONTRADICTORY_STATEMENTS" in categories
    assert "MISSING_SUCCESS_METRICS" in categories
    assert "UNSPECIFIED_NFR" in categories

    conflict = next(i for i in issues if i.category == "CONTRADICTORY_STATEMENTS")
    assert conflict.status == "OPEN"
    assert "clarify" in conflict.clarification_question.lower()

    updated = service.update_status(
        db=db,
        project_id=p.id,
        issue_id=conflict.id,
        new_status="RESOLVED",
        resolution_notes="Sponsor approved 4-hour SLA.",
    )
    assert updated.status == "RESOLVED"
    assert updated.resolved_at is not None
