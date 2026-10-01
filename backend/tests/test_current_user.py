from collections.abc import Iterator
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import get_settings
from app.db.base import Base
from app.db.session import get_db
from app.main import create_app
from app.models.user import User
from app.services.auth import create_access_token, create_refresh_token


@pytest.fixture
def current_user_context() -> Iterator[tuple[TestClient, sessionmaker[Session]]]:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    testing_session = sessionmaker(bind=engine, class_=Session, expire_on_commit=False)

    def override_get_db() -> Iterator[Session]:
        with testing_session() as db:
            yield db

    application = create_app()
    application.dependency_overrides[get_db] = override_get_db
    try:
        yield TestClient(application), testing_session
    finally:
        application.dependency_overrides.clear()
        Base.metadata.drop_all(engine)
        engine.dispose()


def create_test_user(testing_session: sessionmaker[Session]) -> User:
    with testing_session() as db:
        user = User(
            id=uuid4(),
            email="user@example.com",
            password_hash="$argon2id$test-only-hash",
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user


def test_me_without_access_cookie_returns_401(
    current_user_context: tuple[TestClient, sessionmaker[Session]],
) -> None:
    client, _ = current_user_context

    response = client.get("/me")

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid authentication"}


def test_me_with_valid_access_token_returns_safe_public_identity(
    current_user_context: tuple[TestClient, sessionmaker[Session]],
) -> None:
    client, testing_session = current_user_context
    user = create_test_user(testing_session)
    client.cookies.set("access_token", create_access_token(user.id, get_settings()))

    response = client.get("/me")

    assert response.status_code == 200
    assert response.json() == {"id": str(user.id), "email": "user@example.com"}
    assert "password" not in response.json()
    assert "password_hash" not in response.json()


@pytest.mark.parametrize("token", ["not-a-jwt", ""])
def test_me_with_malformed_access_token_returns_401(
    current_user_context: tuple[TestClient, sessionmaker[Session]],
    token: str,
) -> None:
    client, _ = current_user_context
    client.cookies.set("access_token", token)

    response = client.get("/me")

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid authentication"}


def test_me_with_expired_access_token_returns_401(
    current_user_context: tuple[TestClient, sessionmaker[Session]],
) -> None:
    client, _ = current_user_context
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {
            "sub": str(UUID(int=1)),
            "type": "access",
            "iat": now - timedelta(minutes=16),
            "exp": now - timedelta(minutes=1),
        },
        get_settings().jwt_secret_key,
        algorithm=get_settings().jwt_algorithm,
    )
    client.cookies.set("access_token", token)

    response = client.get("/me")

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid authentication"}


def test_me_with_refresh_token_returns_401(
    current_user_context: tuple[TestClient, sessionmaker[Session]],
) -> None:
    client, testing_session = current_user_context
    user = create_test_user(testing_session)
    client.cookies.set("access_token", create_refresh_token(user.id, get_settings()))

    response = client.get("/me")

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid authentication"}


def test_me_with_invalid_signature_returns_401(
    current_user_context: tuple[TestClient, sessionmaker[Session]],
) -> None:
    client, testing_session = current_user_context
    user = create_test_user(testing_session)
    token = jwt.encode(
        {
            "sub": str(user.id),
            "type": "access",
            "iat": datetime.now(timezone.utc),
            "exp": datetime.now(timezone.utc) + timedelta(minutes=15),
        },
        "wrong-secret-that-is-not-configured",
        algorithm=get_settings().jwt_algorithm,
    )
    client.cookies.set("access_token", token)

    response = client.get("/me")

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid authentication"}


def test_me_with_nonexistent_user_returns_401(
    current_user_context: tuple[TestClient, sessionmaker[Session]],
) -> None:
    client, _ = current_user_context
    client.cookies.set("access_token", create_access_token(uuid4(), get_settings()))

    response = client.get("/me")

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid authentication"}
