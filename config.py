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


def _required(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise SettingsError(f"{name} is required")
    return value


def load_settings() -> Settings:
    load_dotenv()

    user_id_raw = _required("ALLOWED_TELEGRAM_USER_ID")
    try:
        user_id = int(user_id_raw)
    except ValueError as exc:
        raise SettingsError("ALLOWED_TELEGRAM_USER_ID must be an integer") from exc

    timeout_raw = os.getenv("MYIT_DESK_REQUEST_TIMEOUT", "10")
    try:
        timeout = float(timeout_raw)
    except ValueError as exc:
        raise SettingsError("MYIT_DESK_REQUEST_TIMEOUT must be a number") from exc

    return Settings(
        telegram_bot_token=_required("TELEGRAM_BOT_TOKEN"),
        allowed_telegram_user_id=user_id,
        api_url=_required("MYIT_DESK_API_URL").rstrip("/"),
        api_token=_required("MYIT_DESK_API_TOKEN"),
        request_timeout=timeout,
    )
