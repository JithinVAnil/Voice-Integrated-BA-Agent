"""Pydantic schemas for project management, memberships, and stakeholder profiles."""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

AppPermission = Literal["ADMIN", "MEMBER", "VIEWER"]
StakeholderRoleType = Literal[
    "PROJECT_SPONSOR",
    "SUBJECT_MATTER_EXPERT",
    "END_USER",
    "PROJECT_OWNER",
    "TECHNICAL_STAKEHOLDER",
    "DECISION_MAKER_APPROVER",
    "OTHER_STAKEHOLDER",
]


class ProjectCreate(BaseModel):
    """Request payload to create a new project."""

    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None


class ProjectUpdate(BaseModel):
    """Request payload to update project metadata."""

    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None


class ProjectResponse(BaseModel):
    """Project details response."""

    id: uuid.UUID
    name: str
    description: str | None
    status: str
    created_by: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProjectMemberAdd(BaseModel):
    """Request payload to add a user to a project with an application permission."""

    user_id: uuid.UUID
    app_permission: AppPermission = "MEMBER"


class ProjectMemberResponse(BaseModel):
    """Project membership response."""

    id: uuid.UUID
    project_id: uuid.UUID
    user_id: uuid.UUID
    app_permission: str
    membership_status: str
    joined_at: datetime

    model_config = {"from_attributes": True}


class StakeholderCreate(BaseModel):
    """Request payload to create a project-specific stakeholder profile."""

    display_name: str = Field(..., min_length=1, max_length=255)
    user_id: uuid.UUID | None = None
    job_title: str | None = Field(default=None, max_length=255)
    department: str | None = Field(default=None, max_length=255)
    identified_autonomously: bool = False


class StakeholderRoleAssign(BaseModel):
    """Request payload to assign a conversational stakeholder role."""

    role: StakeholderRoleType
    is_confirmed: bool = False


class StakeholderRoleResponse(BaseModel):
    """Stakeholder role response."""

    id: uuid.UUID
    role: str
    is_confirmed: bool
    confirmed_at: datetime | None

    model_config = {"from_attributes": True}


class StakeholderResponse(BaseModel):
    """Project stakeholder profile with assigned roles."""

    id: uuid.UUID
    project_id: uuid.UUID
    user_id: uuid.UUID | None
    display_name: str
    job_title: str | None
    department: str | None
    identified_autonomously: bool
    roles: list[StakeholderRoleResponse] = []
    created_at: datetime

    model_config = {"from_attributes": True}
