"""Authentication and user management API endpoints."""

from datetime import datetime, timezone

import jwt
from fastapi import APIRouter, Depends, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.core import User, UserSession
from app.schemas.auth import (
    TokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)
from app.security.auth import (
    create_access_token,
    get_current_user,
    hash_password,
    security_scheme,
    verify_password,
)
from app.utils.config import get_settings
from app.utils.exceptions import AppException

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
)
def register_user(payload: UserRegisterRequest, db: Session = Depends(get_db)) -> User:
    """Create a new user with a securely hashed password."""
    normalized_email = payload.email.strip().lower()
    existing = db.query(User).filter(User.email == normalized_email).first()
    if existing is not None:
        raise AppException(
            message="An account with this email already exists.",
            status_code=status.HTTP_409_CONFLICT,
            error_code="EMAIL_ALREADY_EXISTS",
        )

    user = User(
        email=normalized_email,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        auth_provider="LOCAL",
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=TokenResponse, summary="Authenticate and issue JWT")
def login_user(payload: UserLoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Verify user credentials and issue a revocable JWT access token."""
    normalized_email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == normalized_email).first()
    if user is None or not user.password_hash or not verify_password(
        payload.password, user.password_hash
    ):
        raise AppException(
            message="Invalid email or password.",
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code="INVALID_CREDENTIALS",
        )
    if not user.is_active:
        raise AppException(
            message="User account is inactive.",
            status_code=status.HTTP_403_FORBIDDEN,
            error_code="USER_INACTIVE",
        )

    token, expires_at = create_access_token(user.id, db)
    return TokenResponse(
        access_token=token,
        expires_at=expires_at,
        user=UserResponse.model_validate(user),
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, summary="Revoke current session")
def logout_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security_scheme),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """Revoke the current JWT session so it can no longer be used."""
    if credentials is None:
        return
    settings = get_settings()
    payload = jwt.decode(credentials.credentials, settings.SECRET_KEY, algorithms=["HS256"])
    jti = payload.get("jti")
    if jti:
        session_record = (
            db.query(UserSession)
            .filter(UserSession.token_jti == jti, UserSession.user_id == current_user.id)
            .first()
        )
        if session_record is not None:
            session_record.revoked_at = datetime.now(timezone.utc)
            db.commit()


@router.get("/me", response_model=UserResponse, summary="Get current authenticated user")
def get_me(current_user: User = Depends(get_current_user)) -> User:
    """Return the profile of the currently authenticated user."""
    return current_user
