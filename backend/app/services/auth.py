from argon2 import PasswordHasher, Type
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.user import User
from app.schemas.auth import PublicUser, RegisterRequest

password_hasher = PasswordHasher(type=Type.ID)
USER_EMAIL_UNIQUE_CONSTRAINT = "users_email_key"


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