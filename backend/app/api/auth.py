from fastapi import APIRouter, Cookie, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db
from app.schemas.auth import LoginRequest, PublicUser, RegisterRequest
from app.services.auth import (
    authenticate_user,
    create_access_token,
    create_refresh_token,
    register_user,
    validate_refresh_token,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=PublicUser, status_code=status.HTTP_201_CREATED)
def register(request: RegisterRequest, db: Session = Depends(get_db)) -> PublicUser:
    return register_user(db, request)


@router.post("/login", status_code=status.HTTP_200_OK)
def login(request: LoginRequest, response: Response, db: Session = Depends(get_db)) -> dict[str, str]:
    user = authenticate_user(db, request)
    settings = get_settings()
    response.set_cookie(
        key="access_token",
        value=create_access_token(user.id, settings),
        max_age=900,
        path="/",
        secure=settings.cookie_secure,
        httponly=True,
        samesite="lax",
    )
    response.set_cookie(
        key="refresh_token",
        value=create_refresh_token(user.id, settings),
        max_age=604800,
        path="/auth/refresh",
        secure=settings.cookie_secure,
        httponly=True,
        samesite="lax",
    )
    return {"status": "ok"}


@router.post("/refresh", status_code=status.HTTP_200_OK)
def refresh(
    response: Response,
    refresh_token: str | None = Cookie(default=None),
) -> dict[str, str]:
    settings = get_settings()
    user_id = validate_refresh_token(refresh_token, settings)
    response.set_cookie(
        key="access_token",
        value=create_access_token(user_id, settings),
        max_age=900,
        path="/",
        secure=settings.cookie_secure,
        httponly=True,
        samesite="lax",
    )
    return {"status": "ok"}


@router.post("/logout", status_code=status.HTTP_200_OK)
def logout(response: Response) -> dict[str, str]:
    settings = get_settings()
    response.delete_cookie(
        key="access_token",
        path="/",
        secure=settings.cookie_secure,
        httponly=True,
        samesite="lax",
    )
    response.delete_cookie(
        key="refresh_token",
        path="/auth/refresh",
        secure=settings.cookie_secure,
        httponly=True,
        samesite="lax",
    )
    return {"status": "ok"}