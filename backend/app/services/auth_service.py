"""Authentication, registration, and learner profile service."""

import uuid

import jwt
from fastapi import status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.user import User, UserProfile
from app.repositories.user_repository import UserRepository
from app.schemas.auth import (
    AuthTokenResponse,
    UserLoginRequest,
    UserProfileUpdateRequest,
    UserRegisterRequest,
    UserResponse,
)


class AuthService:
    """Orchestrates user registration, authentication, and profile updates."""

    def __init__(self, db: Session) -> None:
        self.users = UserRepository(db)

    def register(self, payload: UserRegisterRequest) -> AuthTokenResponse:
        """Register a new learner account and issue JWT tokens."""
        existing = self.users.get_by_email(payload.email)
        if existing is not None:
            raise AppError(
                detail="An account with this email already exists.",
                code="email_already_exists",
                status_code=status.HTTP_409_CONFLICT,
            )
        user = self.users.create_user_with_profile(
            email=payload.email,
            password_hash=hash_password(payload.password),
            role="learner",
            display_name=payload.display_name,
            cefr_level=payload.cefr_level.value,
        )
        return self._issue_tokens(user)

    def login(self, payload: UserLoginRequest) -> AuthTokenResponse:
        """Authenticate an existing active user and issue JWT tokens."""
        user = self.users.get_by_email(payload.email)
        if user is None or not verify_password(payload.password, user.password_hash):
            raise AppError(
                detail="Invalid email or password.",
                code="invalid_credentials",
                status_code=status.HTTP_401_UNAUTHORIZED,
            )
        if not user.is_active:
            raise AppError(
                detail="User account is inactive.",
                code="inactive_user",
                status_code=status.HTTP_403_FORBIDDEN,
            )
        return self._issue_tokens(user)

    def refresh(self, refresh_token: str) -> AuthTokenResponse:
        """Validate a refresh token and return a fresh token pair."""
        try:
            claims = decode_token(refresh_token, expected_kind="refresh")
            user_id = uuid.UUID(str(claims["sub"]))
        except (jwt.PyJWTError, ValueError) as exc:
            raise AppError(
                detail="Invalid or expired refresh token.",
                code="invalid_refresh_token",
                status_code=status.HTTP_401_UNAUTHORIZED,
            ) from exc

        user = self.users.get_by_id(user_id)
        if user is None or not user.is_active:
            raise AppError(
                detail="User account not found or inactive.",
                code="inactive_user",
                status_code=status.HTTP_401_UNAUTHORIZED,
            )
        return self._issue_tokens(user)

    def update_profile(self, user: User, payload: UserProfileUpdateRequest) -> UserProfile:
        """Update the authenticated learner's profile settings."""
        if user.profile is None:
            raise AppError(
                detail="User profile not found.",
                code="profile_not_found",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return self.users.update_profile(
            user.profile,
            display_name=payload.display_name,
            cefr_level=payload.cefr_level.value if payload.cefr_level else None,
            daily_goal=payload.daily_goal,
            preferred_topics=payload.preferred_topics,
        )

    def bootstrap_initial_admin(self) -> None:
        """Create an initial admin user if configured via environment variables."""
        settings = get_settings()
        if not settings.first_admin_email or not settings.first_admin_password:
            return
        if self.users.get_by_email(settings.first_admin_email) is not None:
            return
        self.users.create_user_with_profile(
            email=settings.first_admin_email,
            password_hash=hash_password(settings.first_admin_password),
            role="admin",
            display_name="Platform Admin",
            cefr_level="C1",
        )

    def _issue_tokens(self, user: User) -> AuthTokenResponse:
        return AuthTokenResponse(
            access_token=create_access_token(user.id, user.role),
            refresh_token=create_refresh_token(user.id),
            user=UserResponse.model_validate(user),
        )
