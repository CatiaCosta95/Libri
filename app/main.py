import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.db import cassandra, mongodb, redis
from app.routers import feed, likes, posts, users

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Connect MongoDB and Redis
    await mongodb.get_mongodb_client()
    await mongodb.get_mongodb()
    await redis.get_redis()
    logger.info("MongoDB and Redis connected.")

    # Wait for Cassandra to be ready, then init schema
    if not await cassandra.wait_for_cassandra_ready():
        raise RuntimeError("Cassandra did not become ready in time. Exiting.")
    logger.info("Cassandra ready and schema initialized.")

    yield

    # Shutdown
    await mongodb.close_mongodb()
    await redis.close_redis()
    cassandra.close_cassandra()
    logger.info("DB connections closed.")


def create_app() -> FastAPI:
    app = FastAPI(title="Social Network API", lifespan=lifespan)
    app.include_router(users.router)
    app.include_router(posts.router)
    app.include_router(likes.router)
    app.include_router(feed.router)
    return app


app = create_app()
