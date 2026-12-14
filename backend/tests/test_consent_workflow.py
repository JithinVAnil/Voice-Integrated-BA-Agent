"""Automated tests for mandatory Discussion consent workflow."""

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


def _setup_project_and_discussion() -> tuple[dict, dict, str, str]:
    # Register Alice (ADMIN) and Bob (MEMBER)
    client.post(
        "/api/v1/auth/register",
        json={"email": "alice@example.com", "full_name": "Alice", "password": "Password123!"},
    )
    alice_token = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "Password123!"},
    ).json()["access_token"]
    alice_headers = {"Authorization": f"Bearer {alice_token}"}

    bob_id = client.post(
        "/api/v1/auth/register",
        json={"email": "bob@example.com", "full_name": "Bob", "password": "Password123!"},
    ).json()["id"]
    bob_token = client.post(
        "/api/v1/auth/login",
        json={"email": "bob@example.com", "password": "Password123!"},
    ).json()["access_token"]
    bob_headers = {"Authorization": f"Bearer {bob_token}"}

    project_id = client.post(
        "/api/v1/projects",
        json={"name": "Consent Test Project"},
        headers=alice_headers,
    ).json()["id"]

    client.post(
        f"/api/v1/projects/{project_id}/members",
        json={"user_id": bob_id, "app_permission": "MEMBER"},
        headers=alice_headers,
    )

    sh_id = client.post(
        f"/api/v1/projects/{project_id}/stakeholders",
        json={"display_name": "Bob", "user_id": bob_id},
        headers=alice_headers,
    ).json()["id"]

    disc_id = client.post(
        f"/api/v1/projects/{project_id}/discussions",
        json={"stakeholder_id": sh_id, "mode": "VOICE"},
        headers=alice_headers,
    ).json()["id"]

    return alice_headers, bob_headers, project_id, disc_id


def test_consent_missing_blocks_recording() -> None:
    _, bob_headers, project_id, disc_id = _setup_project_and_discussion()
    res = client.post(
        f"/api/v1/projects/{project_id}/discussions/{disc_id}/turns",
        json={"speaker": "STAKEHOLDER", "content": "Hello"},
        headers=bob_headers,
    )
    assert res.status_code == 403
    assert res.json()["error"]["code"] == "CONSENT_REQUIRED"


def test_consent_accepted_allows_recording_and_notice_shown() -> None:
    _, bob_headers, project_id, disc_id = _setup_project_and_discussion()

    notice = client.get(
        f"/api/v1/projects/{project_id}/discussions/{disc_id}/consent/notice",
        headers=bob_headers,
    )
    assert notice.status_code == 200
    version = notice.json()["notice_version"]

    consent = client.post(
        f"/api/v1/projects/{project_id}/discussions/{disc_id}/consent",
        json={
            "consent_given": True,
            "notice_version": version,
            "share_across_project_approved": False,
        },
        headers=bob_headers,
    )
    assert consent.status_code == 201
    assert consent.json()["consent_given"] is True

    turn = client.post(
        f"/api/v1/projects/{project_id}/discussions/{disc_id}/turns",
        json={"speaker": "STAKEHOLDER", "content": "We need 2FA."},
        headers=bob_headers,
    )
    assert turn.status_code == 201


def test_consent_declined_aborts_and_blocks_recording() -> None:
    _, bob_headers, project_id, disc_id = _setup_project_and_discussion()

    consent = client.post(
        f"/api/v1/projects/{project_id}/discussions/{disc_id}/consent",
        json={"consent_given": False, "notice_version": "v1.0-2026-12"},
        headers=bob_headers,
    )
    assert consent.status_code == 201
    assert consent.json()["consent_given"] is False

    turn = client.post(
        f"/api/v1/projects/{project_id}/discussions/{disc_id}/turns",
        json={"speaker": "STAKEHOLDER", "content": "Should be blocked"},
        headers=bob_headers,
    )
    assert turn.status_code == 403
    assert turn.json()["error"]["code"] == "CONSENT_REQUIRED"


def test_consent_withdrawn_halts_recording() -> None:
    _, bob_headers, project_id, disc_id = _setup_project_and_discussion()

    client.post(
        f"/api/v1/projects/{project_id}/discussions/{disc_id}/consent",
        json={"consent_given": True, "notice_version": "v1.0-2026-12"},
        headers=bob_headers,
    )

    withdraw = client.post(
        f"/api/v1/projects/{project_id}/discussions/{disc_id}/consent/withdraw",
        json={"reason": "Participant requested stop"},
        headers=bob_headers,
    )
    assert withdraw.status_code == 200
    assert withdraw.json()["revoked_at"] is not None

    turn = client.post(
        f"/api/v1/projects/{project_id}/discussions/{disc_id}/turns",
        json={"speaker": "STAKEHOLDER", "content": "After withdrawal"},
        headers=bob_headers,
    )
    assert turn.status_code == 403


def test_unauthorised_member_cannot_access_consent_record() -> None:
    alice_headers, bob_headers, project_id, disc_id = _setup_project_and_discussion()

    client.post(
        f"/api/v1/projects/{project_id}/discussions/{disc_id}/consent",
        json={"consent_given": True, "notice_version": "v1.0-2026-12"},
        headers=bob_headers,
    )

    # Register Charlie as another MEMBER (not ADMIN, not the participant)
    charlie_id = client.post(
        "/api/v1/auth/register",
        json={"email": "charlie@example.com", "full_name": "Charlie", "password": "Password123!"},
    ).json()["id"]
    charlie_token = client.post(
        "/api/v1/auth/login",
        json={"email": "charlie@example.com", "password": "Password123!"},
    ).json()["access_token"]
    charlie_headers = {"Authorization": f"Bearer {charlie_token}"}

    client.post(
        f"/api/v1/projects/{project_id}/members",
        json={"user_id": charlie_id, "app_permission": "MEMBER"},
        headers=alice_headers,
    )

    res = client.get(
        f"/api/v1/projects/{project_id}/discussions/{disc_id}/consent",
        headers=charlie_headers,
    )
    assert res.status_code == 403
