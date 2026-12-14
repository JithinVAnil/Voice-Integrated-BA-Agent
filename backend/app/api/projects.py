"""Project management, membership, and stakeholder profile API endpoints."""

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.core import (
    Project,
    ProjectMembership,
    ProjectStakeholder,
    StakeholderRole,
    User,
)
from app.schemas.project import (
    ProjectCreate,
    ProjectMemberAdd,
    ProjectMemberResponse,
    ProjectResponse,
    ProjectUpdate,
    StakeholderCreate,
    StakeholderResponse,
    StakeholderRoleAssign,
    StakeholderRoleResponse,
)
from app.security.auth import get_current_user, require_project_access
from app.utils.exceptions import AppException

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.post(
    "",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new project",
)
def create_project(
    payload: ProjectCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Project:
    """Create a project and assign the creator as an ADMIN member."""
    project = Project(
        name=payload.name.strip(),
        description=payload.description,
        status="ACTIVE",
        created_by=current_user.id,
    )
    db.add(project)
    db.flush()

    membership = ProjectMembership(
        project_id=project.id,
        user_id=current_user.id,
        app_permission="ADMIN",
        membership_status="ACTIVE",
    )
    db.add(membership)
    db.commit()
    db.refresh(project)
    return project


@router.get("", response_model=list[ProjectResponse], summary="List accessible projects")
def list_projects(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Project]:
    """Return only projects where the authenticated user has an active membership."""
    return (
        db.query(Project)
        .join(ProjectMembership, ProjectMembership.project_id == Project.id)
        .filter(
            ProjectMembership.user_id == current_user.id,
            ProjectMembership.membership_status == "ACTIVE",
        )
        .all()
    )


@router.get("/{project_id}", response_model=ProjectResponse, summary="Get project details")
def get_project(
    project_id: uuid.UUID,
    _membership: ProjectMembership = Depends(require_project_access(("ADMIN", "MEMBER", "VIEWER"))),
    db: Session = Depends(get_db),
) -> Project:
    """Return project details if the user is an active member."""
    project = db.query(Project).filter(Project.id == project_id).first()
    if project is None:
        raise AppException("Project not found.", status.HTTP_404_NOT_FOUND, "PROJECT_NOT_FOUND")
    return project


@router.patch("/{project_id}", response_model=ProjectResponse, summary="Update project metadata")
def update_project(
    project_id: uuid.UUID,
    payload: ProjectUpdate,
    _membership: ProjectMembership = Depends(require_project_access(("ADMIN",))),
    db: Session = Depends(get_db),
) -> Project:
    """Update project name or description (requires ADMIN app_permission)."""
    project = db.query(Project).filter(Project.id == project_id).first()
    if project is None:
        raise AppException("Project not found.", status.HTTP_404_NOT_FOUND, "PROJECT_NOT_FOUND")
    if payload.name is not None:
        project.name = payload.name.strip()
    if payload.description is not None:
        project.description = payload.description
    db.commit()
    db.refresh(project)
    return project


@router.post("/{project_id}/archive", response_model=ProjectResponse, summary="Archive a project")
def archive_project(
    project_id: uuid.UUID,
    _membership: ProjectMembership = Depends(require_project_access(("ADMIN",))),
    db: Session = Depends(get_db),
) -> Project:
    """Archive a project (requires ADMIN app_permission)."""
    project = db.query(Project).filter(Project.id == project_id).first()
    if project is None:
        raise AppException("Project not found.", status.HTTP_404_NOT_FOUND, "PROJECT_NOT_FOUND")
    project.status = "ARCHIVED"
    db.commit()
    db.refresh(project)
    return project


@router.post(
    "/{project_id}/members",
    response_model=ProjectMemberResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a member to a project",
)
def add_project_member(
    project_id: uuid.UUID,
    payload: ProjectMemberAdd,
    _membership: ProjectMembership = Depends(require_project_access(("ADMIN",))),
    db: Session = Depends(get_db),
) -> ProjectMembership:
    """Add an authenticated user to a project with explicit application permissions."""
    user = db.query(User).filter(User.id == payload.user_id, User.is_active.is_(True)).first()
    if user is None:
        raise AppException("User not found.", status.HTTP_404_NOT_FOUND, "USER_NOT_FOUND")

    existing = (
        db.query(ProjectMembership)
        .filter(
            ProjectMembership.project_id == project_id,
            ProjectMembership.user_id == payload.user_id,
        )
        .first()
    )
    if existing is not None:
        raise AppException(
            "User is already a member of this project.",
            status.HTTP_409_CONFLICT,
            "MEMBER_ALREADY_EXISTS",
        )

    member = ProjectMembership(
        project_id=project_id,
        user_id=payload.user_id,
        app_permission=payload.app_permission,
        membership_status="ACTIVE",
    )
    db.add(member)
    db.commit()
    db.refresh(member)
    return member


@router.delete(
    "/{project_id}/members/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove a member from a project",
)
def remove_project_member(
    project_id: uuid.UUID,
    user_id: uuid.UUID,
    _membership: ProjectMembership = Depends(require_project_access(("ADMIN",))),
    db: Session = Depends(get_db),
) -> None:
    """Remove a user's membership from a project (requires ADMIN app_permission)."""
    member = (
        db.query(ProjectMembership)
        .filter(
            ProjectMembership.project_id == project_id,
            ProjectMembership.user_id == user_id,
        )
        .first()
    )
    if member is None:
        raise AppException("Project member not found.", status.HTTP_404_NOT_FOUND, "MEMBER_NOT_FOUND")
    db.delete(member)
    db.commit()


@router.post(
    "/{project_id}/stakeholders",
    response_model=StakeholderResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a project-specific stakeholder profile",
)
def create_stakeholder(
    project_id: uuid.UUID,
    payload: StakeholderCreate,
    _membership: ProjectMembership = Depends(require_project_access(("ADMIN", "MEMBER"))),
    db: Session = Depends(get_db),
) -> ProjectStakeholder:
    """Create a stakeholder profile scoped to this project.

    Note: Job title or stakeholder profile creation never grants application permissions.
    """
    stakeholder = ProjectStakeholder(
        project_id=project_id,
        user_id=payload.user_id,
        display_name=payload.display_name.strip(),
        job_title=payload.job_title,
        department=payload.department,
        identified_autonomously=payload.identified_autonomously,
    )
    db.add(stakeholder)
    db.commit()
    db.refresh(stakeholder)
    return stakeholder


@router.get(
    "/{project_id}/stakeholders",
    response_model=list[StakeholderResponse],
    summary="List project stakeholders",
)
def list_stakeholders(
    project_id: uuid.UUID,
    _membership: ProjectMembership = Depends(require_project_access(("ADMIN", "MEMBER", "VIEWER"))),
    db: Session = Depends(get_db),
) -> list[ProjectStakeholder]:
    """List all stakeholder profiles for a project."""
    return (
        db.query(ProjectStakeholder)
        .filter(ProjectStakeholder.project_id == project_id)
        .all()
    )


@router.post(
    "/{project_id}/stakeholders/{stakeholder_id}/roles",
    response_model=StakeholderRoleResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Assign a conversational role to a stakeholder",
)
def assign_stakeholder_role(
    project_id: uuid.UUID,
    stakeholder_id: uuid.UUID,
    payload: StakeholderRoleAssign,
    _membership: ProjectMembership = Depends(require_project_access(("ADMIN", "MEMBER"))),
    db: Session = Depends(get_db),
) -> StakeholderRole:
    """Assign one of multiple conversational roles to a stakeholder.

    Conversational roles are strictly separate from application permissions.
    """
    stakeholder = (
        db.query(ProjectStakeholder)
        .filter(
            ProjectStakeholder.id == stakeholder_id,
            ProjectStakeholder.project_id == project_id,
        )
        .first()
    )
    if stakeholder is None:
        raise AppException(
            "Stakeholder not found in this project.",
            status.HTTP_404_NOT_FOUND,
            "STAKEHOLDER_NOT_FOUND",
        )

    existing = (
        db.query(StakeholderRole)
        .filter(
            StakeholderRole.stakeholder_id == stakeholder_id,
            StakeholderRole.role == payload.role,
        )
        .first()
    )
    if existing is not None:
        raise AppException(
            "Stakeholder already has this role.",
            status.HTTP_409_CONFLICT,
            "ROLE_ALREADY_ASSIGNED",
        )

    role_record = StakeholderRole(
        project_id=project_id,
        stakeholder_id=stakeholder_id,
        role=payload.role,
        is_confirmed=payload.is_confirmed,
        confirmed_at=datetime.now(timezone.utc) if payload.is_confirmed else None,
    )
    db.add(role_record)
    db.commit()
    db.refresh(role_record)
    return role_record
