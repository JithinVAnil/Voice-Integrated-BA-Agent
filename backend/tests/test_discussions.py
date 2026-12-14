"""Automated API tests for Discussion management."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.session import Base, get_db
from app.main import app

test_engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(autouse=True)
def setup_test_db():
    app.dependency_overrides[get_db] = override_get_db
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)
    app.dependency_overrides.clear()


client = TestClient(app)


def _setup() -> tuple[dict, dict, dict, str, str]:
    client.post(
        "/api/v1/auth/register",
        json={"email": "admin@example.com", "full_name": "Admin", "password": "Password123!"},
    )
    admin_token = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "Password123!"},
    ).json()["access_token"]
    admin_h = {"Authorization": f"Bearer {admin_token}"}

    bob_id = client.post(
        "/api/v1/auth/register",
        json={"email": "bob@example.com", "full_name": "Bob", "password": "Password123!"},
    ).json()["id"]
    bob_token = client.post(
        "/api/v1/auth/login",
        json={"email": "bob@example.com", "password": "Password123!"},
    ).json()["access_token"]
    bob_h = {"Authorization": f"Bearer {bob_token}"}

    client.post(
        "/api/v1/auth/register",
        json={"email": "outsider@example.com", "full_name": "Out", "password": "Password123!"},
    )
    out_token = client.post(
        "/api/v1/auth/login",
        json={"email": "outsider@example.com", "password": "Password123!"},
    ).json()["access_token"]
    out_h = {"Authorization": f"Bearer {out_token}"}

    project_id = client.post(
        "/api/v1/projects",
        json={"name": "Discussion Project"},
        headers=admin_h,
    ).json()["id"]

    client.post(
        f"/api/v1/projects/{project_id}/members",
        json={"user_id": bob_id, "app_permission": "MEMBER"},
        headers=admin_h,
    )

    sh_id = client.post(
        f"/api/v1/projects/{project_id}/stakeholders",
        json={"display_name": "Bob", "user_id": bob_id},
        headers=admin_h,
    ).json()["id"]

    disc_id = client.post(
        f"/api/v1/projects/{project_id}/discussions",
        json={"stakeholder_id": sh_id, "mode": "TEXT"},
        headers=admin_h,
    ).json()["id"]

    return admin_h, bob_h, out_h, project_id, disc_id


def test_start_discussion_requires_valid_consent() -> None:
    _, bob_h, _, project_id, disc_id = _setup()
    res = client.post(
        f"/api/v1/projects/{project_id}/discussions/{disc_id}/start",
        headers=bob_h,
    )
    assert res.status_code == 403
    assert res.json()["error"]["code"] == "CONSENT_REQUIRED"


def test_unauthorised_project_access_blocked() -> None:
    _, _, out_h, project_id, disc_id = _setup()
    res = client.get(
        f"/api/v1/projects/{project_id}/discussions/{disc_id}/history",
        headers=out_h,
    )
    assert res.status_code == 403


def test_successful_discussion_lifecycle_and_termination() -> None:
    _, bob_h, _, project_id, disc_id = _setup()

    # 1. Grant consent
    client.post(
        f"/api/v1/projects/{project_id}/discussions/{disc_id}/consent",
        json={"consent_given": True, "notice_version": "v1.0-2026-12"},
        headers=bob_h,
    )

    # 2. Start Discussion
    started = client.post(
        f"/api/v1/projects/{project_id}/discussions/{disc_id}/start",
        headers=bob_h,
    )
    assert started.status_code == 200
    assert started.json()["status"] == "IN_PROGRESS"
    assert started.json()["started_at"] is not None

    # 3. Identify participant & confirm multiple roles
    ident = client.post(
        f"/api/v1/projects/{project_id}/discussions/{disc_id}/identify-participant",
        json={"display_name": "Bob S.", "job_title": "Lead Architect"},
        headers=bob_h,
    )
    assert ident.status_code == 200

    roles = client.post(
        f"/api/v1/projects/{project_id}/discussions/{disc_id}/confirm-roles",
        json={"roles": ["TECHNICAL_STAKEHOLDER", "SUBJECT_MATTER_EXPERT"]},
        headers=bob_h,
    )
    assert roles.status_code == 200
    assert len(roles.json()["confirmed_roles"]) == 2

    # 4. Handle messages & context
    turn = client.post(
        f"/api/v1/projects/{project_id}/discussions/{disc_id}/turns",
        json={"speaker": "STAKEHOLDER", "content": "We need SSO."},
        headers=bob_h,
    )
    assert turn.status_code == 201

    ctx = client.get(
        f"/api/v1/projects/{project_id}/discussions/{disc_id}/context",
        headers=bob_h,
    )
    assert ctx.status_code == 200
    assert ctx.json()["private_turn_count"] == 1

    # 5. Persist private summary & terminate
    summary = client.post(
        f"/api/v1/projects/{project_id}/discussions/{disc_id}/summary",
        json={"summary_text": "Participant requested SSO."},
        headers=bob_h,
    )
    assert summary.status_code == 201
    assert summary.json()["visibility"] == "PRIVATE"

    ended = client.post(
        f"/api/v1/projects/{project_id}/discussions/{disc_id}/end",
        headers=bob_h,
    )
    assert ended.status_code == 200
    assert ended.json()["status"] == "COMPLETED"
    assert ended.json()["ended_at"] is not None
