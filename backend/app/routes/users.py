from fastapi import APIRouter, Depends

from app.core.dependencies import get_current_user
from app.db.models import User
from app.schemas import UserResponse


router = APIRouter(prefix="/users", tags=["Local Users"])


@router.get("/me", response_model=UserResponse)
def get_profile(user: User = Depends(get_current_user)):
    return user
