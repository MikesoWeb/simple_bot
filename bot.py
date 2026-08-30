from collections.abc import Callable
from functools import wraps
from typing import Any

import telebot
from telebot import types

from api_client import MyITDeskAPIError, MyITDeskClient
from config import Settings
from export_utils import ExportFormat, export_future_tasks


HELP_TEXT = """Команды MyIT Desk:

/tasks - активные задачи
/today - задачи на сегодня
/overdue - просроченные задачи
/export - будущие задачи в Excel
/export csv - будущие задачи в CSV
/new - добавить задачу
/help - показать справку

Формат создания:
/new Название | task | high | 2026-08-20

Типы: request, task, idea, note
Приоритеты: low, normal, high, critical
Срок можно не указывать.
"""


def _task_text(task: dict[str, Any]) -> str:
    task_id = task.get("id", "?")
    title = task.get("title", "Без названия")
    kind = task.get("kind", "task")
    status = task.get("status", "unknown")
    priority = task.get("priority", "normal")
    due = task.get("due") or "без срока"
    category = task.get("category") or "без категории"

    return (
        f"#{task_id} - {title}\n"
        f"Тип: {kind}\n"
        f"Статус: {status}\n"
        f"Приоритет: {priority}\n"
        f"Срок: {due}\n"
        f"Категория: {category}"
    )


def _export_format(message_text: str | None) -> ExportFormat:
    value = message_text.partition(" ")[2].strip().lower() if message_text else ""
    if not value or value == "xlsx":
        return "xlsx"
    if value == "csv":
        return "csv"
    raise ValueError("Укажи формат xlsx или csv.")


def create_bot(settings: Settings) -> telebot.TeleBot:
    bot = telebot.TeleBot(settings.telegram_bot_token)
    client = MyITDeskClient(
        settings.api_url,
        settings.api_token,
        settings.request_timeout,
    )

    def private(handler: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(handler)
        def wrapped(message: types.Message, *args: Any, **kwargs: Any) -> Any:
            user_id = message.from_user.id if message.from_user else None
            if user_id != settings.allowed_telegram_user_id:
                bot.reply_to(message, "Доступ запрещён.")
                return None
            return handler(message, *args, **kwargs)

        return wrapped

    def show_tasks(message: types.Message, scope: str) -> None:
        try:
            tasks = client.list_tasks(scope)
        except MyITDeskAPIError as exc:
            bot.reply_to(message, f"Не удалось получить данные: {exc}")
            return

        if not tasks:
            bot.reply_to(message, "Задач не найдено.")
            return

        for task in tasks:
            keyboard = None
            task_id = task.get("id")
            if isinstance(task_id, int) and task.get("status") != "completed":
                keyboard = types.InlineKeyboardMarkup()
                keyboard.add(
                    types.InlineKeyboardButton(
                        "Выполнить",
                        callback_data=f"complete:{task_id}",
                    )
                )
            bot.send_message(message.chat.id, _task_text(task), reply_markup=keyboard)

    @bot.message_handler(commands=["start", "help"])
    @private
    def help_command(message: types.Message) -> None:
        bot.reply_to(message, HELP_TEXT)

    @bot.message_handler(commands=["tasks"])
    @private
    def tasks_command(message: types.Message) -> None:
        show_tasks(message, "active")

    @bot.message_handler(commands=["today"])
    @private
    def today_command(message: types.Message) -> None:
        show_tasks(message, "today")

    @bot.message_handler(commands=["overdue"])
    @private
    def overdue_command(message: types.Message) -> None:
        show_tasks(message, "overdue")

    @bot.message_handler(commands=["export"])
    @private
    def export_command(message: types.Message) -> None:
        try:
            export_format = _export_format(message.text)
            tasks = client.list_tasks("future")
        except ValueError as exc:
            bot.reply_to(message, str(exc))
            return
        except MyITDeskAPIError as exc:
            bot.reply_to(message, f"Не удалось получить данные: {exc}")
            return

        if not tasks:
            bot.reply_to(message, "Будущих задач не найдено.")
            return

        output, filename = export_future_tasks(tasks, export_format)
        bot.send_document(
            message.chat.id,
            output,
            visible_file_name=filename,
            caption=f"Будущие задачи: {len(tasks)}",
        )

    @bot.message_handler(commands=["new"])
    @private
    def new_command(message: types.Message) -> None:
        raw = message.text.partition(" ")[2].strip() if message.text else ""
        if not raw:
            bot.reply_to(message, HELP_TEXT)
            return

        parts = [part.strip() for part in raw.split("|")]
        if len(parts) not in (3, 4):
            bot.reply_to(message, "Неверный формат. Используй /help.")
            return

        title, kind, priority = parts[:3]
        due = parts[3] if len(parts) == 4 and parts[3] else None

        if kind not in {"request", "task", "idea", "note"}:
            bot.reply_to(message, "Неизвестный тип задачи.")
            return
        if priority not in {"low", "normal", "high", "critical"}:
            bot.reply_to(message, "Неизвестный приоритет.")
            return

        try:
            task = client.create_task(title, kind, priority, due)
        except MyITDeskAPIError as exc:
            bot.reply_to(message, f"Не удалось создать задачу: {exc}")
            return

        bot.reply_to(message, f"Задача создана.\n\n{_task_text(task)}")

    @bot.callback_query_handler(func=lambda call: call.data.startswith("complete:"))
    def complete_callback(call: types.CallbackQuery) -> None:
        user_id = call.from_user.id if call.from_user else None
        if user_id != settings.allowed_telegram_user_id:
            bot.answer_callback_query(call.id, "Доступ запрещён.")
            return

        try:
            task_id = int(call.data.split(":", 1)[1])
            client.complete_task(task_id)
        except (ValueError, MyITDeskAPIError) as exc:
            bot.answer_callback_query(call.id, f"Ошибка: {exc}")
            return

        bot.answer_callback_query(call.id, "Задача выполнена.")
        if call.message:
            bot.edit_message_reply_markup(
                call.message.chat.id,
                call.message.message_id,
                reply_markup=None,
            )

    return bot
