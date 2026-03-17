from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class FeedPost(BaseModel):
    """Single post in feed (hydrated content + optional like count)."""
    post_id: UUID
    author_id: UUID
    content: str
    created_at: datetime
    likes: int = 0


class FeedItem(BaseModel):
    """Feed entry: post ID and optional hydrated content."""
    post_id: UUID
    created_at: datetime
    content: str | None = None
    author_id: UUID | None = None
    likes: int = 0
