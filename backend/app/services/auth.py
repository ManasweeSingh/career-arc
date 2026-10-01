from datetime import datetime, timedelta, timezone
from uuid import UUID

from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from fastapi import Cookie, Depends, HTTPException, status
import jwt
from jwt.exceptions import InvalidTokenError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import LoginRequest, PublicUser, RegisterRequest

password_hasher = PasswordHasher(type=Type.ID)
USER_EMAIL_UNIQUE_CONSTRAINT = "users_email_key"
ACCESS_TOKEN_TYPE = "access"
REFRESH_TOKEN_TYPE = "refresh"
ACCESS_TOKEN_LIFETIME = timedelta(minutes=15)
REFRESH_TOKEN_LIFETIME = timedelta(days=7)


def is_user_email_unique_violation(error: IntegrityError) -> bool:
    original_error = error.orig
    if getattr(original_error, "sqlstate", None) == "23505":
        diagnostics = getattr(original_error, "diag", None)
        return getattr(diagnostics, "constraint_name", None) == USER_EMAIL_UNIQUE_CONSTRAINT

    return str(original_error) == "UNIQUE constraint failed: users.email"


def register_user(db: Session, request: RegisterRequest) -> PublicUser:
    normalized_email = str(request.email).strip().lower()
    existing_user = db.scalar(select(User).where(User.email == normalized_email))
    if existing_user is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered",
        )

    user = User(
        email=normalized_email,
        password_hash=password_hasher.hash(request.password),
    )
    db.add(user)

    try:
        db.commit()
    except IntegrityError as error:
        if not is_user_email_unique_violation(error):
            raise
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered",
        ) from error

    db.refresh(user)
    return PublicUser.model_validate(user, from_attributes=True)


def invalid_credentials() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid credentials",
    )


def authenticate_user(db: Session, request: LoginRequest) -> User:
    normalized_email = str(request.email).strip().lower()
    user = db.scalar(select(User).where(User.email == normalized_email))
    if user is None:
        raise invalid_credentials()

    try:
        password_hasher.verify(user.password_hash, request.password)
    except (InvalidHashError, VerificationError, VerifyMismatchError) as error:
        raise invalid_credentials() from error

    return user


def _create_token(user_id: UUID, token_type: str, lifetime: timedelta, settings: Settings) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "type": token_type,
        "iat": now,
        "exp": now + lifetime,
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def create_access_token(user_id: UUID, settings: Settings) -> str:
    return _create_token(user_id, ACCESS_TOKEN_TYPE, ACCESS_TOKEN_LIFETIME, settings)


def create_refresh_token(user_id: UUID, settings: Settings) -> str:
    return _create_token(user_id, REFRESH_TOKEN_TYPE, REFRESH_TOKEN_LIFETIME, settings)


def invalid_refresh_token() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid refresh token",
    )


def _validate_token(token: str | None, expected_type: str, error: HTTPException, settings: Settings) -> UUID:
    if token is None:
        raise error

    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
            options={"require": ["exp", "sub", "type"]},
        )
        if payload.get("type") != expected_type:
            raise error
        return UUID(payload["sub"])
    except (InvalidTokenError, ValueError, TypeError, KeyError) as jwt_error:
        raise error from jwt_error


def validate_refresh_token(token: str | None, settings: Settings) -> UUID:
    return _validate_token(token, REFRESH_TOKEN_TYPE, invalid_refresh_token(), settings)


def invalid_access_token() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid authentication",
    )


def validate_access_token(token: str | None, settings: Settings) -> UUID:
    return _validate_token(token, ACCESS_TOKEN_TYPE, invalid_access_token(), settings)


def get_current_user(
    access_token: str | None = Cookie(default=None),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> User:
    user_id = validate_access_token(access_token, settings)
    try:
        user = db.scalar(select(User).where(User.id == user_id))
    except SQLAlchemyError as error:
        raise invalid_access_token() from error
    if user is None:
        raise invalid_access_token()
    return user