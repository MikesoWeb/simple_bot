import logging

from bot import create_bot
from config import SettingsError, load_settings


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    try:
        settings = load_settings()
    except SettingsError as exc:
        raise SystemExit(f"Configuration error: {exc}") from exc

    logging.getLogger(__name__).info("MyIT Desk Telegram bot started")
    bot = create_bot(settings)
    bot.infinity_polling(skip_pending=True, timeout=20, long_polling_timeout=20)


if __name__ == "__main__":
    main()
