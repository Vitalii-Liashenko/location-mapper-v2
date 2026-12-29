import pytest

from location_mapper.config import Settings


def test_env_variable_overrides_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_PORT", "9000")

    assert Settings(_env_file=None).app_port == 9000
