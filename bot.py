from collections.abc import Callable
from functools import wraps
from threading import Lock
from typing import Any

import telebot
from telebot import types

from api_client import MyITDeskAPIError, MyITDeskClient
from config import Settings


HELP_TEXT = """Команды MyIT Desk:

/tasks - активные задачи
/today - задачи на сегодня
/overdue - просроченные задачи
/critical - критические задачи
/status - состояние бота и API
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


def _status_text(api_latency_ms: int | None) -> str:
    if api_latency_ms is None:
        return "Бот: работает\nMyIT Desk API: недоступен"
    return f"Бот: работает\nMyIT Desk API: доступен\nЗадержка: {api_latency_ms} мс"


def create_bot(settings: Settings) -> telebot.TeleBot:
    bot = telebot.TeleBot(settings.telegram_bot_token)
    client = MyITDeskClient(
        settings.api_url,
        settings.api_token,
        settings.request_timeout,
        settings.max_retries,
    )
    completion_lock = Lock()
    completing_task_ids: set[int] = set()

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
                        callback_data=f"confirm:{task_id}",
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

    @bot.message_handler(commands=["critical"])
    @private
    def critical_command(message: types.Message) -> None:
        show_tasks(message, "critical")

    @bot.message_handler(commands=["status"])
    @private
    def status_command(message: types.Message) -> None:
        try:
            latency = client.health_check()
        except MyITDeskAPIError:
            bot.reply_to(message, _status_text(None))
            return
        bot.reply_to(message, _status_text(latency))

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

    @bot.callback_query_handler(func=lambda call: call.data.startswith("confirm:"))
    def confirm_callback(call: types.CallbackQuery) -> None:
        user_id = call.from_user.id if call.from_user else None
        if user_id != settings.allowed_telegram_user_id:
            bot.answer_callback_query(call.id, "Доступ запрещён.")
            return
        try:
            task_id = int(call.data.split(":", 1)[1])
        except ValueError:
            bot.answer_callback_query(call.id, "Некорректный номер задачи.")
            return
        keyboard = types.InlineKeyboardMarkup()
        keyboard.row(
            types.InlineKeyboardButton("Да, выполнить", callback_data=f"complete:{task_id}"),
            types.InlineKeyboardButton("Отмена", callback_data=f"cancel:{task_id}"),
        )
        bot.answer_callback_query(call.id, "Подтверди действие.")
        if call.message:
            bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=keyboard)

    @bot.callback_query_handler(func=lambda call: call.data.startswith("cancel:"))
    def cancel_callback(call: types.CallbackQuery) -> None:
        user_id = call.from_user.id if call.from_user else None
        if user_id != settings.allowed_telegram_user_id:
            bot.answer_callback_query(call.id, "Доступ запрещён.")
            return
        bot.answer_callback_query(call.id, "Действие отменено.")
        if call.message:
            bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)

    @bot.callback_query_handler(func=lambda call: call.data.startswith("complete:"))
    def complete_callback(call: types.CallbackQuery) -> None:
        user_id = call.from_user.id if call.from_user else None
        if user_id != settings.allowed_telegram_user_id:
            bot.answer_callback_query(call.id, "Доступ запрещён.")
            return

        try:
            task_id = int(call.data.split(":", 1)[1])
        except ValueError as exc:
            bot.answer_callback_query(call.id, f"Ошибка: {exc}")
            return

        with completion_lock:
            if task_id in completing_task_ids:
                bot.answer_callback_query(call.id, "Задача уже обрабатывается.")
                return
            completing_task_ids.add(task_id)

        try:
            client.complete_task(task_id)
        except MyITDeskAPIError as exc:
            bot.answer_callback_query(call.id, f"Ошибка: {exc}")
            return
        finally:
            with completion_lock:
                completing_task_ids.discard(task_id)

        bot.answer_callback_query(call.id, "Задача выполнена.")
        if call.message:
            bot.edit_message_reply_markup(
                call.message.chat.id,
                call.message.message_id,
                reply_markup=None,
            )

    return bot
