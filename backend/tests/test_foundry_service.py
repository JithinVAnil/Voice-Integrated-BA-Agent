"""Mocked unit tests for Microsoft Foundry integration service."""

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.services.foundry_service import FoundryService, FoundryServiceError


def test_foundry_not_configured_raises_error() -> None:
    service = FoundryService()
    with pytest.raises(FoundryServiceError) as exc_info:
        service.send_discussion_turn(
            project_id="proj-1",
            discussion_id="disc-1",
            participant_roles=["END_USER"],
            shared_context="None",
            user_message="Hello",
        )
    assert exc_info.value.error_code == "FOUNDRY_NOT_CONFIGURED"


def test_foundry_successful_response() -> None:
    mock_client = MagicMock()
    mock_openai = MagicMock()
    mock_openai.responses.create.return_value = SimpleNamespace(
        output_text="Thank you. What is your primary workflow?"
    )
    mock_client.get_openai_client.return_value = mock_openai

    service = FoundryService(client=mock_client)
    reply = service.send_discussion_turn(
        project_id="proj-1",
        discussion_id="disc-1",
        participant_roles=["END_USER"],
        shared_context="Claims portal",
        user_message="I submit claims daily.",
    )
    assert "primary workflow" in reply
    mock_openai.responses.create.assert_called_once()


def test_foundry_retries_on_timeout_then_succeeds() -> None:
    mock_client = MagicMock()
    mock_openai = MagicMock()
    mock_openai.responses.create.side_effect = [
        TimeoutError("timed out"),
        SimpleNamespace(output_text="Recovered response"),
    ]
    mock_client.get_openai_client.return_value = mock_openai

    service = FoundryService(client=mock_client)
    reply = service.send_discussion_turn(
        project_id="proj-1",
        discussion_id="disc-1",
        participant_roles=["TECHNICAL_STAKEHOLDER"],
        shared_context="",
        user_message="We use PostgreSQL.",
    )
    assert reply == "Recovered response"
    assert mock_openai.responses.create.call_count == 2
