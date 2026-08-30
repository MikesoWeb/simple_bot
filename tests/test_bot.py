from bot import HELP_TEXT, _status_text, _task_text


def test_task_text_contains_main_fields() -> None:
    text = _task_text(
        {
            "id": 42,
            "title": "Проверить принтер",
            "kind": "task",
            "status": "in_progress",
            "priority": "high",
            "due": "2026-08-20",
            "category": "Печать",
        }
    )

    assert "#42 - Проверить принтер" in text
    assert "Приоритет: high" in text
    assert "Срок: 2026-08-20" in text


def test_help_contains_critical_command() -> None:
    assert "/critical - критические задачи" in HELP_TEXT


def test_status_text_hides_technical_details_when_api_is_down() -> None:
    assert _status_text(None) == "Бот: работает\nMyIT Desk API: недоступен"


def test_status_text_contains_latency() -> None:
    assert "Задержка: 84 мс" in _status_text(84)
