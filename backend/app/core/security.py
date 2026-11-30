"""Argon2id password hashing and JWT token helpers."""

import uuid
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

from app.core.config import get_settings

_password_hasher = PasswordHasher()


class TokenKind(StrEnum):
    """Supported JWT token purposes."""

    ACCESS = "access"
    REFRESH = "refresh"


def hash_password(password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a plaintext password against an Argon2id hash."""
    try:
        return _password_hasher.verify(password_hash, password)
    except (VerifyMismatchError, InvalidHashError):
        return False


def create_token(
    subject: uuid.UUID | str,
    kind: TokenKind,
    expires_delta: timedelta,
    extra_claims: dict[str, Any] | None = None,
) -> str:
    """Encode a signed JWT token."""
    settings = get_settings()
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": str(subject),
        "type": kind.value,
        "iat": now,
        "exp": now + expires_delta,
        "iss": settings.app_name,
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.secret_key, algorithm="HS256")


def create_access_token(user_id: uuid.UUID, role: str) -> str:
    """Create a short-lived access token."""
    settings = get_settings()
    return create_token(
        subject=user_id,
        kind=TokenKind.ACCESS,
        expires_delta=timedelta(minutes=settings.access_token_expire_minutes),
        extra_claims={"role": role},
    )


def create_refresh_token(user_id: uuid.UUID) -> str:
    """Create a longer-lived refresh token."""
    settings = get_settings()
    return create_token(
        subject=user_id,
        kind=TokenKind.REFRESH,
        expires_delta=timedelta(days=settings.refresh_token_expire_days),
    )


def decode_token(token: str, expected_kind: str | None = None) -> dict[str, Any]:
    """Decode and validate a JWT token, optionally enforcing token kind."""
    settings = get_settings()
    payload = jwt.decode(
        token,
        settings.secret_key,
        algorithms=["HS256"],
        options={"require": ["sub", "exp", "type"]},
    )
    if expected_kind and payload.get("type") != expected_kind:
        raise jwt.InvalidTokenError("Unexpected token type.")
    return dict(payload)
