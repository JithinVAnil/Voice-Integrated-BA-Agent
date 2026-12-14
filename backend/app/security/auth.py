"""Authentication, password hashing, JWT session management, and project RBAC."""

import uuid
from datetime import datetime, timedelta, timezone
from typing import Callable, Iterable

import bcrypt
import jwt
from fastapi import Depends, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.core import ProjectMembership, User, UserSession
from app.utils.config import get_settings
from app.utils.exceptions import AppException, ProjectIsolationException

security_scheme = HTTPBearer(auto_error=False)


def hash_password(plain_password: str) -> str:
    """Hash a plain-text password using bcrypt."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plain-text password against a bcrypt hash."""
    return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))


def create_access_token(user_id: uuid.UUID, db: Session) -> tuple[str, datetime]:
    """Create a signed JWT and persist a revocable UserSession record."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    jti = str(uuid.uuid4())

    payload = {
        "sub": str(user_id),
        "jti": jti,
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    token = jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")

    session_record = UserSession(
        user_id=user_id,
        token_jti=jti,
        expires_at=expires_at,
    )
    db.add(session_record)
    db.commit()

    return token, expires_at


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Validate Bearer JWT, check session revocation, and return the active User."""
    if credentials is None or not credentials.credentials:
        raise AppException(
            message="Authentication credentials were not provided.",
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code="UNAUTHORIZED",
        )

    settings = get_settings()
    try:
        payload = jwt.decode(credentials.credentials, settings.SECRET_KEY, algorithms=["HS256"])
        user_id = uuid.UUID(payload["sub"])
        jti = payload["jti"]
    except (jwt.PyJWTError, KeyError, ValueError) as exc:
        raise AppException(
            message="Invalid or expired authentication token.",
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code="INVALID_TOKEN",
        ) from exc

    session_record = (
        db.query(UserSession)
        .filter(UserSession.token_jti == jti, UserSession.revoked_at.is_(None))
        .first()
    )
    if session_record is None:
        raise AppException(
            message="Session has been revoked or does not exist.",
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code="SESSION_REVOKED",
        )

    user = db.query(User).filter(User.id == user_id, User.is_active.is_(True)).first()
    if user is None:
        raise AppException(
            message="User account not found or inactive.",
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code="USER_INACTIVE",
        )
    return user


def require_project_access(
    allowed_permissions: Iterable[str] = ("ADMIN", "MEMBER", "VIEWER"),
) -> Callable[..., ProjectMembership]:
    """Dependency factory enforcing project membership and application permissions.

    Conversational stakeholder roles (StakeholderRole) never grant application permissions.
    """
    allowed_set = set(allowed_permissions)

    def _dependency(
        project_id: uuid.UUID,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> ProjectMembership:
        membership = (
            db.query(ProjectMembership)
            .filter(
                ProjectMembership.project_id == project_id,
                ProjectMembership.user_id == current_user.id,
                ProjectMembership.membership_status == "ACTIVE",
            )
            .first()
        )
        if membership is None:
            raise ProjectIsolationException("You do not have access to this project.")
        if membership.app_permission not in allowed_set:
            raise ProjectIsolationException(
                f"Insufficient project permissions. Required: {', '.join(sorted(allowed_set))}."
            )
        return membership

    return _dependency
