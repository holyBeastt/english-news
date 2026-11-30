"""User profile endpoints."""

from fastapi import APIRouter

from app.api.v1.deps import CurrentUser, DbSession
from app.schemas.auth import UserProfileResponse, UserProfileUpdateRequest
from app.services.auth_service import AuthService

router = APIRouter(prefix="/users")


@router.get("/me/profile", response_model=UserProfileResponse)
def get_my_profile(current_user: CurrentUser) -> UserProfileResponse:
    """Return the current learner's profile and target CEFR level."""
    return UserProfileResponse.model_validate(current_user.profile)


@router.patch("/me/profile", response_model=UserProfileResponse)
def update_my_profile(
    payload: UserProfileUpdateRequest,
    current_user: CurrentUser,
    db: DbSession,
) -> UserProfileResponse:
    """Update learner preferences."""
    profile = AuthService(db).update_profile(current_user, payload)
    return UserProfileResponse.model_validate(profile)
