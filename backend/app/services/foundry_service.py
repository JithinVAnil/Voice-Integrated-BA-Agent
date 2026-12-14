"""Microsoft Foundry Agent integration service (backend-only)."""

import logging
import time
from typing import Any

from fastapi import status

from app.utils.config import get_settings
from app.utils.exceptions import AppException

logger = logging.getLogger(__name__)


class FoundryServiceError(AppException):
    """Raised when Microsoft Foundry communication fails."""

    def __init__(self, message: str, error_code: str = "FOUNDRY_ERROR") -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_502_BAD_GATEWAY,
            error_code=error_code,
        )


class FoundryService:
    """Client wrapper for Microsoft Foundry AIProjectClient with retries and diagnostics."""

    def __init__(self, client: Any | None = None) -> None:
        self._settings = get_settings()
        self._client = client

    def _get_client(self) -> Any:
        """Lazily initialize AIProjectClient using DefaultAzureCredential."""
        if self._client is not None:
            return self._client

        endpoint = self._settings.AZURE_FOUNDRY_PROJECT_ENDPOINT.strip()
        if not endpoint:
            raise FoundryServiceError(
                "Microsoft Foundry project endpoint is not configured.",
                error_code="FOUNDRY_NOT_CONFIGURED",
            )

        try:
            from azure.ai.projects import AIProjectClient
            from azure.identity import DefaultAzureCredential

            self._client = AIProjectClient(
                endpoint=endpoint,
                credential=DefaultAzureCredential(),
            )
            return self._client
        except Exception as exc:
            logger.error("Failed to initialize Microsoft Foundry client: %s", type(exc).__name__)
            raise FoundryServiceError(
                "Unable to initialize Microsoft Foundry client.",
                error_code="FOUNDRY_INIT_FAILED",
            ) from exc

    def send_discussion_turn(
        self,
        *,
        project_id: str,
        discussion_id: str,
        participant_roles: list[str],
        shared_context: str,
        user_message: str,
    ) -> str:
        """Send a Discussion turn with role and project context to the Foundry agent.

        Retries transient connection/timeout errors with exponential backoff.
        """
        client = self._get_client()
        max_retries = max(1, self._settings.AZURE_FOUNDRY_MAX_RETRIES)
        model_name = self._settings.AZURE_FOUNDRY_DEPLOYMENT_NAME or "gpt-4o-mini"

        system_instructions = (
            "You are the autonomous Business Analyst Agent. "
            "Use 'Discussion', never 'Interview'. "
            f"Project ID: {project_id}. Discussion ID: {discussion_id}. "
            f"Confirmed Participant Roles: {', '.join(participant_roles) or 'Unconfirmed'}. "
            f"Authorised Shared Context: {shared_context}"
        )

        last_exc: Exception | None = None
        for attempt in range(1, max_retries + 1):
            try:
                openai_client = client.get_openai_client()
                response = openai_client.responses.create(
                    model=model_name,
                    instructions=system_instructions,
                    input=user_message,
                    timeout=self._settings.AZURE_FOUNDRY_TIMEOUT_SECONDS,
                )
                logger.info(
                    "Foundry response received for discussion=%s (attempt=%d)",
                    discussion_id,
                    attempt,
                )
                return str(response.output_text)
            except TimeoutError as exc:
                last_exc = exc
                logger.warning(
                    "Foundry timeout for discussion=%s (attempt=%d/%d)",
                    discussion_id,
                    attempt,
                    max_retries,
                )
            except ConnectionError as exc:
                last_exc = exc
                logger.warning(
                    "Foundry connection error for discussion=%s (attempt=%d/%d)",
                    discussion_id,
                    attempt,
                    max_retries,
                )
            except Exception as exc:
                logger.error(
                    "Unexpected Foundry error for discussion=%s: %s",
                    discussion_id,
                    type(exc).__name__,
                )
                raise FoundryServiceError(
                    "Microsoft Foundry request failed.",
                    error_code="FOUNDRY_REQUEST_FAILED",
                ) from exc

            if attempt < max_retries:
                time.sleep(0.2 * attempt)

        raise FoundryServiceError(
            "Microsoft Foundry request timed out or failed after retries.",
            error_code="FOUNDRY_UNAVAILABLE",
        ) from last_exc
