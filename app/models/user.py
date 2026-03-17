from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class UserProfileCreate(BaseModel):
    """Input for creating a user profile (complex profile)."""
    user_id: UUID
    name: str
    email: EmailStr
    bio: str | None = None
    avatar_url: str | None = None
    location: str | None = None
    website: str | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class UserProfile(BaseModel):
    """User profile as stored/returned (e.g. from MongoDB)."""
    user_id: UUID
    name: str
    email: EmailStr
    bio: str | None = None
    avatar_url: str | None = None
    location: str | None = None
    website: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}
