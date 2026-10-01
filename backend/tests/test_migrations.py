import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


@pytest.fixture
def migration_config() -> Config:
    database_url = os.environ.get("TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("TEST_DATABASE_URL is required for database integration tests")

    config = Config(str(Path(__file__).parents[1] / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", database_url)
    return config


def test_upgrade_head_creates_users_table(migration_config: Config) -> None:
    database_url = os.environ["TEST_DATABASE_URL"]
    engine = create_engine(database_url)

    try:
        command.downgrade(migration_config, "base")
        command.upgrade(migration_config, "head")
        inspector = inspect(engine)

        assert inspector.has_table("users")
        columns = {column["name"]: column for column in inspector.get_columns("users")}
        assert set(columns) == {"id", "email", "password_hash", "created_at", "updated_at"}
        assert columns["id"]["nullable"] is False
        assert columns["email"]["nullable"] is False
        assert columns["password_hash"]["nullable"] is False
        assert any(
            constraint["name"] is not None and "email" in constraint["column_names"]
            for constraint in inspector.get_unique_constraints("users")
        )
    finally:
        command.downgrade(migration_config, "base")
        engine.dispose()


def test_downgrade_removes_users_table(migration_config: Config) -> None:
    database_url = os.environ["TEST_DATABASE_URL"]
    engine = create_engine(database_url)

    try:
        command.upgrade(migration_config, "head")
        command.downgrade(migration_config, "base")

        assert not inspect(engine).has_table("users")
    finally:
        engine.dispose()
