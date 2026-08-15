from bot import create_bot
from config import SettingsError, load_settings


def main() -> None:
    try:
        settings = load_settings()
    except SettingsError as exc:
        raise SystemExit(f"Configuration error: {exc}") from exc

    bot = create_bot(settings)
    print("MyIT Desk Telegram bot started")
    bot.infinity_polling(skip_pending=True)


if __name__ == "__main__":
    main()
