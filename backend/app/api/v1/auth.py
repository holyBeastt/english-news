"""Authentication endpoints."""

from fastapi import APIRouter, Depends, Request, status

from app.api.v1.deps import CurrentUser, DbSession
from app.core.config import get_settings
from app.core.rate_limit import rate_limiter
from app.schemas.auth import (
    AuthTokenResponse,
    TokenRefreshRequest,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth")


def _auth_rate_limit(request: Request) -> None:
    settings = get_settings()
    client_host = request.client.host if request.client else "unknown"
    rate_limiter.check(
        f"auth:{client_host}",
        max_requests=settings.rate_limit_auth_per_minute,
        window_seconds=60,
    )


@router.post(
    "/register",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(_auth_rate_limit)],
)
def register(
    payload: UserRegisterRequest,
    db: DbSession,
) -> AuthTokenResponse:
    """Register a new learner account."""
    return AuthService(db).register(payload)


@router.post(
    "/login",
    response_model=AuthTokenResponse,
    dependencies=[Depends(_auth_rate_limit)],
)
def login(
    payload: UserLoginRequest,
    db: DbSession,
) -> AuthTokenResponse:
    """Authenticate with email and password."""
    return AuthService(db).login(payload)


@router.post("/refresh", response_model=AuthTokenResponse)
def refresh_tokens(
    payload: TokenRefreshRequest,
    db: DbSession,
) -> AuthTokenResponse:
    """Refresh access token using a valid refresh token."""
    return AuthService(db).refresh(payload.refresh_token)


@router.get("/me", response_model=UserResponse)
def me(current_user: CurrentUser) -> UserResponse:
    """Return the currently authenticated user."""
    return UserResponse.model_validate(current_user)
