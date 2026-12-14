"""Automated API tests for authentication, project management, and stakeholder roles."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.session import Base, get_db
from app.main import app

SQLALCHEMY_TEST_URL = "sqlite:///:memory:"
test_engine = create_engine(
    SQLALCHEMY_TEST_URL,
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


def _register_and_login(email: str, full_name: str, password: str = "StrongPass123!") -> tuple[str, str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": full_name, "password": password},
    )
    assert reg.status_code == 201
    user_id = reg.json()["id"]

    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200
    token = login.json()["access_token"]
    return user_id, token


def test_user_registration_login_and_logout() -> None:
    _, token = _register_and_login("alice@example.com", "Alice")
    headers = {"Authorization": f"Bearer {token}"}

    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "alice@example.com"

    logout = client.post("/api/v1/auth/logout", headers=headers)
    assert logout.status_code == 204

    me_after = client.get("/api/v1/auth/me", headers=headers)
    assert me_after.status_code == 401


def test_project_crud_archive_and_isolation() -> None:
    _, alice_token = _register_and_login("alice@example.com", "Alice")
    _, bob_token = _register_and_login("bob@example.com", "Bob")

    alice_headers = {"Authorization": f"Bearer {alice_token}"}
    bob_headers = {"Authorization": f"Bearer {bob_token}"}

    created = client.post(
        "/api/v1/projects",
        json={"name": "Claims Portal", "description": "Insurance claims"},
        headers=alice_headers,
    )
    assert created.status_code == 201
    project_id = created.json()["id"]

    # Bob is not a member -> 403
    bob_get = client.get(f"/api/v1/projects/{project_id}", headers=bob_headers)
    assert bob_get.status_code == 403

    # Alice updates and archives
    updated = client.patch(
        f"/api/v1/projects/{project_id}",
        json={"name": "Claims Portal v2"},
        headers=alice_headers,
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Claims Portal v2"

    archived = client.post(f"/api/v1/projects/{project_id}/archive", headers=alice_headers)
    assert archived.status_code == 200
    assert archived.json()["status"] == "ARCHIVED"


def test_members_permissions_and_multiple_stakeholder_roles() -> None:
    _, alice_token = _register_and_login("alice@example.com", "Alice")
    bob_id, bob_token = _register_and_login("bob@example.com", "Bob")

    alice_headers = {"Authorization": f"Bearer {alice_token}"}
    bob_headers = {"Authorization": f"Bearer {bob_token}"}

    project_id = client.post(
        "/api/v1/projects",
        json={"name": "ERP Migration"},
        headers=alice_headers,
    ).json()["id"]

    # Add Bob as VIEWER
    add_bob = client.post(
        f"/api/v1/projects/{project_id}/members",
        json={"user_id": bob_id, "app_permission": "VIEWER"},
        headers=alice_headers,
    )
    assert add_bob.status_code == 201

    # Bob can view, but cannot update (requires ADMIN)
    assert client.get(f"/api/v1/projects/{project_id}", headers=bob_headers).status_code == 200
    assert (
        client.patch(
            f"/api/v1/projects/{project_id}",
            json={"name": "Hacked"},
            headers=bob_headers,
        ).status_code
        == 403
    )

    # Create stakeholder profile with high-ranking job_title and multiple roles
    sh = client.post(
        f"/api/v1/projects/{project_id}/stakeholders",
        json={
            "display_name": "Bob Smith",
            "user_id": bob_id,
            "job_title": "VP of Engineering",
            "identified_autonomously": True,
        },
        headers=alice_headers,
    )
    assert sh.status_code == 201
    stakeholder_id = sh.json()["id"]

    r1 = client.post(
        f"/api/v1/projects/{project_id}/stakeholders/{stakeholder_id}/roles",
        json={"role": "TECHNICAL_STAKEHOLDER", "is_confirmed": True},
        headers=alice_headers,
    )
    assert r1.status_code == 201

    r2 = client.post(
        f"/api/v1/projects/{project_id}/stakeholders/{stakeholder_id}/roles",
        json={"role": "SUBJECT_MATTER_EXPERT", "is_confirmed": False},
        headers=alice_headers,
    )
    assert r2.status_code == 201

    # Bob's job_title or stakeholder roles still do NOT grant ADMIN app_permission
    assert (
        client.post(f"/api/v1/projects/{project_id}/archive", headers=bob_headers).status_code
        == 403
    )

    # Remove Bob from project
    rem = client.delete(f"/api/v1/projects/{project_id}/members/{bob_id}", headers=alice_headers)
    assert rem.status_code == 204
    assert client.get(f"/api/v1/projects/{project_id}", headers=bob_headers).status_code == 403
