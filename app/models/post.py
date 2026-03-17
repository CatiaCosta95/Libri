from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class PostCreate(BaseModel):
    """Input for creating a post."""
    author_id: UUID
    content: str
    created_at: datetime = Field(default_factory=datetime.utcnow)


class PostResponse(BaseModel):
    """Post as returned from API (from MongoDB)."""
    post_id: UUID
    author_id: UUID
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}
