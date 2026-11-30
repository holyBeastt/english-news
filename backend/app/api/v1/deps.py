"""Shared FastAPI dependencies for authentication, authorization, and database access."""

import uuid
from typing import Annotated

import jwt
from fastapi import Depends, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.security import decode_token
from app.db.session import get_db
from app.models.user import User
from app.repositories.user_repository import UserRepository

_bearer_scheme = HTTPBearer(auto_error=False)

DbSession = Annotated[Session, Depends(get_db)]
BearerCredentials = Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)]


def get_current_user(
    credentials: BearerCredentials,
    db: DbSession,
) -> User:
    """Resolve and validate the currently authenticated active user."""
    if credentials is None or not credentials.credentials:
        raise AppError(
            detail="Authentication credentials were not provided.",
            code="not_authenticated",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    try:
        claims = decode_token(credentials.credentials, expected_kind="access")
        user_id = uuid.UUID(str(claims["sub"]))
    except (jwt.PyJWTError, ValueError) as exc:
        raise AppError(
            detail="Invalid or expired access token.",
            code="invalid_token",
            status_code=status.HTTP_401_UNAUTHORIZED,
        ) from exc

    user = UserRepository(db).get_by_id(user_id)
    if user is None or not user.is_active:
        raise AppError(
            detail="User not found or inactive.",
            code="inactive_user",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_admin(current_user: CurrentUser) -> User:
    """Ensure the authenticated user has administrator privileges."""
    if current_user.role != "admin":
        raise AppError(
            detail="Administrator access required.",
            code="forbidden",
            status_code=status.HTTP_403_FORBIDDEN,
        )
    return current_user


AdminUser = Annotated[User, Depends(require_admin)]
