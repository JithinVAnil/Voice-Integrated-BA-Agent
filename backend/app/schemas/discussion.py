"""Pydantic schemas for Discussion management."""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class ParticipantIdentifyRequest(BaseModel):
    """Autonomous or explicit participant identification during a Discussion."""

    display_name: str = Field(..., min_length=1, max_length=255)
    job_title: str | None = Field(default=None, max_length=255)
    department: str | None = Field(default=None, max_length=255)


class RoleConfirmationRequest(BaseModel):
    """Confirm one or more conversational stakeholder roles."""

    roles: list[
        Literal[
            "PROJECT_SPONSOR",
            "SUBJECT_MATTER_EXPERT",
            "END_USER",
            "PROJECT_OWNER",
            "TECHNICAL_STAKEHOLDER",
            "DECISION_MAKER_APPROVER",
            "OTHER_STAKEHOLDER",
        ]
    ] = Field(..., min_length=1)


class DiscussionSummaryRequest(BaseModel):
    """Persist a Discussion summary (private by default)."""

    summary_text: str = Field(..., min_length=1)


class DiscussionSummaryResponse(BaseModel):
    """Discussion summary response."""

    id: uuid.UUID
    discussion_id: uuid.UUID
    summary_text: str
    visibility: str
    created_at: datetime

    model_config = {"from_attributes": True}


class DiscussionDetailResponse(BaseModel):
    """Detailed Discussion session status and timestamps."""

    id: uuid.UUID
    project_id: uuid.UUID
    stakeholder_id: uuid.UUID
    mode: str
    status: str
    started_at: datetime | None
    ended_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}
