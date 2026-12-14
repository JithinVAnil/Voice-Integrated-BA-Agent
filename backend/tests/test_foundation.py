"""Automated tests for the backend foundation."""

from fastapi.testclient import TestClient

from app.main import app
from app.utils.config import get_settings
from app.utils.exceptions import ConsentRequiredException

client = TestClient(app)


def test_health_endpoint_returns_ok() -> None:
    """Health-check endpoint responds with 200 and expected keys."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "environment" in data
    assert data["database"] in {"connected", "unavailable"}


def test_openapi_docs_available() -> None:
    """Swagger UI and OpenAPI schema are served."""
    docs_response = client.get("/docs")
    assert docs_response.status_code == 200

    schema_response = client.get("/api/v1/openapi.json")
    assert schema_response.status_code == 200
    assert "paths" in schema_response.json()


def test_settings_defaults_have_no_real_secrets() -> None:
    """Default configuration does not contain real Azure credentials."""
    settings = get_settings()
    assert settings.AZURE_FOUNDRY_PROJECT_ENDPOINT == ""
    assert settings.AZURE_FOUNDRY_AGENT_ID == ""


def test_centralised_exception_handler() -> None:
    """Custom AppException is formatted consistently by the global handler."""

    @app.get("/api/v1/_test_consent_error")
    def _raise_consent() -> None:
        raise ConsentRequiredException()

    response = client.get("/api/v1/_test_consent_error")
    assert response.status_code == 403
    body = response.json()
    assert body["error"]["code"] == "CONSENT_REQUIRED"
