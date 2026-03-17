import asyncio
from uuid import UUID

from fastapi import APIRouter, HTTPException

from app.db import cassandra, mongodb, redis
from app.models import FeedPost

router = APIRouter(prefix="/feed", tags=["feed"])


@router.get("/{user_id}", response_model=list[FeedPost])
async def get_feed(user_id: UUID, limit: int = 100):
    """Retrieve post IDs from Cassandra for the user's timeline, then hydrate content from MongoDB."""
    posts_coll = mongodb.get_posts_collection()
    if posts_coll is None:
        raise HTTPException(status_code=503, detail="Database not available")

    loop = asyncio.get_event_loop()
    timeline_rows = await loop.run_in_executor(
        None,
        cassandra.get_timeline_for_user,
        user_id,
        limit,
    )
    if not timeline_rows:
        return []

    post_ids = [str(pid) for pid, _ in timeline_rows]
    # Preserve order from Cassandra (newest first)
    cursor = posts_coll.find({"_id": {"$in": post_ids}})
    post_docs = {doc["_id"]: doc for doc in await cursor.to_list(length=limit)}

    r = await redis.get_redis()
    result = []
    for post_id, created_at in timeline_rows:
        pid_str = str(post_id)
        doc = post_docs.get(pid_str)
        if doc is None:
            continue
        likes_raw = await r.get(f"like:{pid_str}")
        likes = int(likes_raw) if likes_raw else 0
        result.append(
            FeedPost(
                post_id=post_id,
                author_id=UUID(doc["author_id"]),
                content=doc["content"],
                created_at=doc["created_at"],
                likes=likes,
            )
        )
    return result
