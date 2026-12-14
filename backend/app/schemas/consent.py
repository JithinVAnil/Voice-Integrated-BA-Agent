"""Pydantic schemas for the mandatory Discussion consent workflow."""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class ConsentNoticeResponse(BaseModel):
    """Approved Discussion Recording and Data Usage Notice."""

    notice_version: str
    title: str
    body: str


class ConsentDecisionRequest(BaseModel):
    """Explicit affirmative or declined consent decision."""

    consent_given: bool
    notice_version: str = Field(..., min_length=1, max_length=50)
    share_across_project_approved: bool = Field(
        default=False,
        description="Separate from recording consent: whether confirmed outputs may be shared.",
    )


class ConsentWithdrawRequest(BaseModel):
    """Request payload for withdrawing previously granted consent."""

    reason: str | None = Field(default=None, max_length=500)


class ConsentRecordResponse(BaseModel):
    """Stored consent record."""

    id: uuid.UUID
    project_id: uuid.UUID
    discussion_id: uuid.UUID
    stakeholder_id: uuid.UUID
    consent_given: bool
    consent_text_version: str
    consented_at: datetime
    revoked_at: datetime | None

    model_config = {"from_attributes": True}


class DiscussionCreateRequest(BaseModel):
    """Create a new Discussion in PENDING_CONSENT state."""

    stakeholder_id: uuid.UUID
    mode: str = Field(..., pattern="^(VOICE|TEXT)$")


class DiscussionResponse(BaseModel):
    """Discussion session response."""

    id: uuid.UUID
    project_id: uuid.UUID
    stakeholder_id: uuid.UUID
    mode: str
    status: str

    model_config = {"from_attributes": True}


class DiscussionTurnRequest(BaseModel):
    """Submit a Discussion turn (gated by active consent)."""

    speaker: str = Field(..., pattern="^(AI_AGENT|STAKEHOLDER)$")
    content: str = Field(..., min_length=1)
