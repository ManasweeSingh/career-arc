import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_settings_load_from_environment() -> None:
    settings = Settings(_env_file=None)

    assert settings.app_name == "AI Career Coach API"
    assert settings.database_url.endswith("/ai_career_coach")
    assert settings.environment == "test"
    assert settings.jwt_algorithm == "HS256"
    assert settings.cookie_secure is False


@pytest.mark.parametrize(
    ("variable", "field"),
    [
        ("APP_NAME", "app_name"),
        ("DATABASE_URL", "database_url"),
        ("ENVIRONMENT", "environment"),
        ("JWT_SECRET_KEY", "jwt_secret_key"),
        ("JWT_ALGORITHM", "jwt_algorithm"),
    ],
)
def test_settings_fail_when_required_variable_is_missing(
    monkeypatch: pytest.MonkeyPatch,
    variable: str,
    field: str,
) -> None:
    monkeypatch.delenv(variable, raising=False)

    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None)

    assert field in str(error.value)
