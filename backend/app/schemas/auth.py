"""Authentication and user profile schemas."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.schemas.common import CEFRLevel


class UserRegisterRequest(BaseModel):
    """Payload to register a new learner account."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(default="", max_length=120)
    cefr_level: CEFRLevel = CEFRLevel.B1


class UserLoginRequest(BaseModel):
    """Payload to log in with email and password."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class TokenRefreshRequest(BaseModel):
    """Payload to exchange a refresh token for a new access token."""

    refresh_token: str = Field(min_length=10)


class UserProfileResponse(BaseModel):
    """Learner profile response."""

    model_config = ConfigDict(from_attributes=True)

    display_name: str
    cefr_level: CEFRLevel
    daily_goal: int
    preferred_topics: list[str]


class UserProfileUpdateRequest(BaseModel):
    """Partial update payload for learner preferences."""

    display_name: str | None = Field(default=None, max_length=120)
    cefr_level: CEFRLevel | None = None
    daily_goal: int | None = Field(default=None, ge=1, le=50)
    preferred_topics: list[str] | None = Field(default=None, max_length=10)


class UserResponse(BaseModel):
    """Authenticated user representation (never includes password_hash)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    role: str
    is_active: bool
    created_at: datetime
    profile: UserProfileResponse | None = None


class AuthTokenResponse(BaseModel):
    """JWT access/refresh token pair with authenticated user summary."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"  # noqa: S105
    user: UserResponse
