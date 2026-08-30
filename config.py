import os
from dataclasses import dataclass

from dotenv import load_dotenv


class SettingsError(RuntimeError):
    pass


@dataclass(frozen=True)
class Settings:
    telegram_bot_token: str
    allowed_telegram_user_id: int
    api_url: str
    api_token: str
    request_timeout: float = 10.0
    max_retries: int = 2


def _required(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise SettingsError(f"{name} is required")
    return value


def load_settings() -> Settings:
    load_dotenv()
    try:
        user_id = int(_required("ALLOWED_TELEGRAM_USER_ID"))
    except ValueError as exc:
        raise SettingsError("ALLOWED_TELEGRAM_USER_ID must be an integer") from exc
    try:
        timeout = float(os.getenv("MYIT_DESK_REQUEST_TIMEOUT", "10"))
        max_retries = int(os.getenv("MYIT_DESK_MAX_RETRIES", "2"))
    except ValueError as exc:
        raise SettingsError("Timeout and retries must be numbers") from exc
    if timeout <= 0:
        raise SettingsError("MYIT_DESK_REQUEST_TIMEOUT must be positive")
    if not 0 <= max_retries <= 5:
        raise SettingsError("MYIT_DESK_MAX_RETRIES must be between 0 and 5")
    return Settings(
        telegram_bot_token=_required("TELEGRAM_BOT_TOKEN"),
        allowed_telegram_user_id=user_id,
        api_url=_required("MYIT_DESK_API_URL").rstrip("/"),
        api_token=_required("MYIT_DESK_API_TOKEN"),
        request_timeout=timeout,
        max_retries=max_retries,
    )
