from collections.abc import Iterator

import pytest
from argon2 import PasswordHasher
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db
from app.main import create_app
from app.models.user import User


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