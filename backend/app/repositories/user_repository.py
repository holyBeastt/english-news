"""User and learner profile persistence repository."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.user import User, UserProfile


class UserRepository:
    """Data access helpers for users and profiles."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, user_id: uuid.UUID) -> User | None:
        """Fetch user with profile by UUID."""
        stmt = select(User).options(selectinload(User.profile)).where(User.id == user_id)
        return self.db.scalar(stmt)

    def get_by_email(self, email: str) -> User | None:
        """Fetch user with profile by normalized lowercase email."""
        normalized = email.strip().lower()
        stmt = select(User).options(selectinload(User.profile)).where(User.email == normalized)
        return self.db.scalar(stmt)

    def create_user_with_profile(
        self,
        *,
        email: str,
        password_hash: str,
        role: str = "learner",
        display_name: str = "",
        cefr_level: str = "B1",
    ) -> User:
        """Create a user and default learner profile in a single transaction."""
        user = User(
            email=email.strip().lower(),
            password_hash=password_hash,
            role=role,
            is_active=True,
        )
        profile = UserProfile(
            user=user,
            display_name=display_name.strip(),
            cefr_level=cefr_level,
        )
        self.db.add(user)
        self.db.add(profile)
        self.db.commit()
        self.db.refresh(user)
        return user

    def update_profile(
        self,
        profile: UserProfile,
        *,
        display_name: str | None = None,
        cefr_level: str | None = None,
        daily_goal: int | None = None,
        preferred_topics: list[str] | None = None,
    ) -> UserProfile:
        """Persist profile preference updates."""
        if display_name is not None:
            profile.display_name = display_name.strip()
        if cefr_level is not None:
            profile.cefr_level = cefr_level
        if daily_goal is not None:
            profile.daily_goal = daily_goal
        if preferred_topics is not None:
            profile.preferred_topics = preferred_topics
        self.db.add(profile)
        self.db.commit()
        self.db.refresh(profile)
        return profile
