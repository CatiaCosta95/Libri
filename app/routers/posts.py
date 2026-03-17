import asyncio
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException

from app.db import cassandra, mongodb
from app.models import PostCreate, PostResponse

router = APIRouter(prefix="/posts", tags=["posts"])


@router.post("", response_model=PostResponse)
async def create_post(body: PostCreate):
    """Save post to MongoDB and fan-out post ID to followers' timelines in Cassandra."""
    posts = mongodb.get_posts_collection()
    followers_coll = mongodb.get_followers_collection()
    if posts is None or followers_coll is None:
        raise HTTPException(status_code=503, detail="Database not available")

    post_id = uuid4()
    created_at = body.created_at
    doc = {
        "_id": str(post_id),
        "post_id": str(post_id),
        "author_id": str(body.author_id),
        "content": body.content,
        "created_at": created_at,
    }
    await posts.insert_one(doc)

    # Fan-out: get followers of author_id, insert into each follower's timeline in Cassandra
    cursor = followers_coll.find({"user_id": str(body.author_id)})
    follower_ids = [f["follower_id"] for f in await cursor.to_list(length=10000)]
    loop = asyncio.get_event_loop()
    for fid in follower_ids:
        uid = fid if isinstance(fid, UUID) else UUID(fid)
        await loop.run_in_executor(None, cassandra.insert_timeline_row, uid, post_id, created_at)
    # Also add to author's own timeline (so they see their posts in feed)
    await loop.run_in_executor(
        None,
        cassandra.insert_timeline_row,
        body.author_id,
        post_id,
        created_at,
    )

    return PostResponse(post_id=post_id, author_id=body.author_id, content=body.content, created_at=created_at)
