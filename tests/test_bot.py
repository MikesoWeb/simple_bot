from bot import _export_format, _task_text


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


def test_export_format_defaults_to_xlsx() -> None:
    assert _export_format("/export") == "xlsx"
    assert _export_format("/export xlsx") == "xlsx"


def test_export_format_accepts_csv() -> None:
    assert _export_format("/export csv") == "csv"
