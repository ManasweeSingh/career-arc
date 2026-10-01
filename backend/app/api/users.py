from fastapi import APIRouter, Depends

from app.models.user import User
from app.schemas.auth import PublicUser
from app.services.auth import get_current_user

router = APIRouter(tags=["users"])


@router.get("/me", response_model=PublicUser)
def get_me(current_user: User = Depends(get_current_user)) -> PublicUser:
    return PublicUser.model_validate(current_user, from_attributes=True)