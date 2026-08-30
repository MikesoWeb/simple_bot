import pytest

from config import SettingsError, load_settings


BASE_ENV = {
    "TELEGRAM_BOT_TOKEN": "telegram-token",
    "ALLOWED_TELEGRAM_USER_ID": "123456789",
    "MYIT_DESK_API_URL": "https://desk.example.com/",
    "MYIT_DESK_API_TOKEN": "api-token",
}


def test_load_settings_reads_retry_options(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in BASE_ENV.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("MYIT_DESK_REQUEST_TIMEOUT", "7.5")
    monkeypatch.setenv("MYIT_DESK_MAX_RETRIES", "3")

    settings = load_settings()

    assert settings.api_url == "https://desk.example.com"
    assert settings.request_timeout == 7.5
    assert settings.max_retries == 3


def test_load_settings_rejects_too_many_retries(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in BASE_ENV.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("MYIT_DESK_MAX_RETRIES", "6")

    with pytest.raises(SettingsError):
        load_settings()
