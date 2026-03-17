from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.config import settings

_client: AsyncIOMotorClient | None = None
_db: AsyncIOMotorDatabase | None = None


async def get_mongodb_client() -> AsyncIOMotorClient:
    global _client
    if _client is None:
        _client = AsyncIOMotorClient(settings.mongodb_url)
    return _client


async def get_mongodb() -> AsyncIOMotorDatabase:
    global _db
    if _db is None:
        client = await get_mongodb_client()
        _db = client.get_database("social")
    return _db


def get_users_collection():
    """Return users collection; call from async code after get_mongodb() is initialized."""
    return _db.users if _db is not None else None


def get_posts_collection():
    return _db.posts if _db is not None else None


def get_followers_collection():
    return _db.followers if _db is not None else None


async def close_mongodb():
    global _client, _db
    if _client is not None:
        _client.close()
        _client = None
        _db = None
