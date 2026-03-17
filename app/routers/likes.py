from uuid import UUID

from fastapi import APIRouter, HTTPException

from app.db import redis

router = APIRouter(tags=["likes"])


@router.post("/like/{post_id}")
async def like_post(post_id: UUID):
    """Increment like counter for the post in Redis."""
    r = await redis.get_redis()
    key = f"like:{post_id}"
    count = await r.incr(key)
    return {"post_id": str(post_id), "likes": count}
