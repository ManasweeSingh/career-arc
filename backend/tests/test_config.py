import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_settings_load_from_environment() -> None:
    settings = Settings(_env_file=None)

    assert settings.app_name == "AI Career Coach API"
    assert settings.database_url.endswith("/ai_career_coach")
    assert settings.environment == "test"


@pytest.mark.parametrize(
    ("variable", "field"),
    [
        ("APP_NAME", "app_name"),
        ("DATABASE_URL", "database_url"),
        ("ENVIRONMENT", "environment"),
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
