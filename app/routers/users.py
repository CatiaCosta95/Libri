from fastapi import APIRouter, HTTPException

from app.db import mongodb
from app.models import UserProfile, UserProfileCreate

router = APIRouter(prefix="/users", tags=["users"])


@router.post("", response_model=UserProfile)
async def create_user(profile: UserProfileCreate):
    """Save a complex profile to MongoDB."""
    users = mongodb.get_users_collection()
    if users is None:
        raise HTTPException(status_code=503, detail="Database not available")
    try:
        doc = profile.model_dump(mode="json")
        doc["_id"] = str(profile.user_id)
        await users.insert_one(doc)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
    return UserProfile(**profile.model_dump())
