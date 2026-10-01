from collections.abc import Iterator
from datetime import datetime, timedelta, timezone
from uuid import UUID

import pytest
from argon2 import PasswordHasher
from fastapi.testclient import TestClient
import jwt
from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.core.config import get_settings
from app.db.session import get_db
from app.main import create_app
from app.models.user import User

TEST_EMAIL = "user@example.com"
TEST_PASSWORD = "correct horse"


@pytest.fixture
def auth_context() -> Iterator[tuple[TestClient, sessionmaker[Session]]]:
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


def test_register_returns_only_public_fields_and_persists_normalized_email(
    auth_context: tuple[TestClient, sessionmaker[Session]],
) -> None:
    client, testing_session = auth_context

    response = client.post(
        "/auth/register",
        json={"email": "  User@Example.COM ", "password": "correct horse"},
    )

    assert response.status_code == 201
    assert set(response.json()) == {"id", "email"}
    assert "password" not in response.json()
    assert "password_hash" not in response.json()

    with testing_session() as db:
        user = db.scalar(select(User).where(User.email == "user@example.com"))

    assert user is not None
    assert user.email == "user@example.com"
    assert user.password_hash != "correct horse"
    assert user.password_hash.startswith("$argon2id$")
    assert PasswordHasher().verify(user.password_hash, "correct horse")


def test_duplicate_normalized_email_returns_conflict(
    auth_context: tuple[TestClient, sessionmaker[Session]],
) -> None:
    client, _ = auth_context
    client.post("/auth/register", json={"email": "user@example.com", "password": "correct horse"})

    response = client.post(
        "/auth/register",
        json={"email": "  USER@EXAMPLE.COM ", "password": "another password"},
    )

    assert response.status_code == 409


@pytest.mark.parametrize(
    "payload",
    [
        {"email": "valid@example.com", "password": "short"},
        {"email": "not-an-email", "password": "correct horse"},
    ],
)
def test_registration_validation_returns_unprocessable_entity(
    auth_context: tuple[TestClient, sessionmaker[Session]],
    payload: dict[str, str],
) -> None:
    client, _ = auth_context

    response = client.post("/auth/register", json=payload)

    assert response.status_code == 422


class IntegrityErrorSession(Session):
    def commit(self) -> None:
        class Diagnostics:
            constraint_name = "users_email_key"

        class UniqueViolation:
            sqlstate = "23505"
            diag = Diagnostics()

        raise IntegrityError("insert", {}, UniqueViolation())


def test_integrity_error_returns_controlled_conflict_response() -> None:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    failing_session = sessionmaker(bind=engine, class_=IntegrityErrorSession)

    def override_get_db() -> Iterator[Session]:
        with failing_session() as db:
            yield db

    application = create_app()
    application.dependency_overrides[get_db] = override_get_db
    try:
        response = TestClient(application).post(
            "/auth/register",
            json={"email": "user@example.com", "password": "correct horse"},
        )
    finally:
        application.dependency_overrides.clear()
        Base.metadata.drop_all(engine)
        engine.dispose()

    assert response.status_code == 409
    assert response.json() == {"detail": "Email is already registered"}


class UnrelatedIntegrityErrorSession(Session):
    def commit(self) -> None:
        raise IntegrityError("insert", {}, Exception("unrelated constraint failure"))


def test_unrelated_integrity_error_is_not_reported_as_duplicate_email() -> None:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    failing_session = sessionmaker(bind=engine, class_=UnrelatedIntegrityErrorSession)

    def override_get_db() -> Iterator[Session]:
        with failing_session() as db:
            yield db

    application = create_app()
    application.dependency_overrides[get_db] = override_get_db
    try:
        with pytest.raises(IntegrityError):
            TestClient(application).post(
                "/auth/register",
                json={"email": "user@example.com", "password": "correct horse"},
            )
    finally:
        application.dependency_overrides.clear()
        Base.metadata.drop_all(engine)
        engine.dispose()


def register_for_login(client: TestClient) -> None:
    response = client.post(
        "/auth/register",
        json={"email": TEST_EMAIL, "password": TEST_PASSWORD},
    )
    assert response.status_code == 201


def test_valid_login_sets_http_only_cookies_and_returns_no_credentials(
    auth_context: tuple[TestClient, sessionmaker[Session]],
) -> None:
    client, _ = auth_context
    register_for_login(client)

    response = client.post(
        "/auth/login",
        json={"email": "  USER@EXAMPLE.COM ", "password": TEST_PASSWORD},
    )

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert "password" not in response.json()
    assert "password_hash" not in response.json()
    assert "access_token" not in response.json()
    assert "refresh_token" not in response.json()

    set_cookie_headers = response.headers.get_list("set-cookie")
    access_cookie = next(header for header in set_cookie_headers if header.startswith("access_token="))
    refresh_cookie = next(header for header in set_cookie_headers if header.startswith("refresh_token="))
    assert "HttpOnly" in access_cookie
    assert "HttpOnly" in refresh_cookie
    assert "Path=/;" in access_cookie
    assert "Path=/auth/refresh;" in refresh_cookie
    assert "SameSite=lax" in access_cookie
    assert "SameSite=lax" in refresh_cookie


def test_login_access_token_contains_identity_and_type(
    auth_context: tuple[TestClient, sessionmaker[Session]],
) -> None:
    client, testing_session = auth_context
    register_for_login(client)

    response = client.post(
        "/auth/login",
        json={"email": TEST_EMAIL, "password": TEST_PASSWORD},
    )

    with testing_session() as db:
        user = db.scalar(select(User).where(User.email == TEST_EMAIL))
    assert user is not None

    claims = jwt.decode(
        response.cookies["access_token"],
        get_settings().jwt_secret_key,
        algorithms=[get_settings().jwt_algorithm],
    )
    assert claims["sub"] == str(user.id)
    assert claims["type"] == "access"


@pytest.mark.parametrize("password", ["wrong password", "short"])
def test_login_rejects_invalid_password_with_generic_401(
    auth_context: tuple[TestClient, sessionmaker[Session]],
    password: str,
) -> None:
    client, _ = auth_context
    register_for_login(client)

    response = client.post(
        "/auth/login",
        json={"email": TEST_EMAIL, "password": password},
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid credentials"}


def test_login_rejects_nonexistent_email_without_revealing_account_state(
    auth_context: tuple[TestClient, sessionmaker[Session]],
) -> None:
    client, _ = auth_context

    response = client.post(
        "/auth/login",
        json={"email": "missing@example.com", "password": TEST_PASSWORD},
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid credentials"}


def test_refresh_with_valid_refresh_token_sets_new_access_cookie(
    auth_context: tuple[TestClient, sessionmaker[Session]],
) -> None:
    client, _ = auth_context
    register_for_login(client)
    login_response = client.post(
        "/auth/login",
        json={"email": TEST_EMAIL, "password": TEST_PASSWORD},
    )
    refresh_token = login_response.cookies["refresh_token"]
    client.cookies.clear()
    client.cookies.set("refresh_token", refresh_token)

    response = client.post("/auth/refresh")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert "access_token" in response.cookies
    assert "refresh_token" not in response.json()


def test_refresh_rejects_access_token(
    auth_context: tuple[TestClient, sessionmaker[Session]],
) -> None:
    client, _ = auth_context
    register_for_login(client)
    login_response = client.post(
        "/auth/login",
        json={"email": TEST_EMAIL, "password": TEST_PASSWORD},
    )
    client.cookies.clear()
    client.cookies.set("refresh_token", login_response.cookies["access_token"])

    response = client.post("/auth/refresh")

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid refresh token"}


@pytest.mark.parametrize("token", ["not-a-token", ""])
def test_refresh_rejects_invalid_token(
    auth_context: tuple[TestClient, sessionmaker[Session]],
    token: str,
) -> None:
    client, _ = auth_context
    client.cookies.set("refresh_token", token)

    response = client.post("/auth/refresh")

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid refresh token"}


def test_refresh_rejects_expired_token(
    auth_context: tuple[TestClient, sessionmaker[Session]],
) -> None:
    client, _ = auth_context
    now = datetime.now(timezone.utc)
    expired_token = jwt.encode(
        {
            "sub": str(UUID(int=1)),
            "type": "refresh",
            "iat": now - timedelta(days=8),
            "exp": now - timedelta(minutes=1),
        },
        get_settings().jwt_secret_key,
        algorithm=get_settings().jwt_algorithm,
    )
    client.cookies.set("refresh_token", expired_token)

    response = client.post("/auth/refresh")

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid refresh token"}


def test_logout_clears_both_authentication_cookies(
    auth_context: tuple[TestClient, sessionmaker[Session]],
) -> None:
    client, _ = auth_context
    register_for_login(client)
    client.post("/auth/login", json={"email": TEST_EMAIL, "password": TEST_PASSWORD})

    response = client.post("/auth/logout")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    set_cookie_headers = response.headers.get_list("set-cookie")
    assert any(
        header.startswith("access_token=") and "Max-Age=0" in header and "Path=/;" in header
        for header in set_cookie_headers
    )
    assert any(
        header.startswith("refresh_token=")
        and "Max-Age=0" in header
        and "Path=/auth/refresh;" in header
        for header in set_cookie_headers
    )