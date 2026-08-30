from datetime import date
from io import BytesIO

from openpyxl import load_workbook

from export_utils import export_future_tasks


TASKS = [
    {
        "id": 42,
        "title": "Проверить принтер",
        "kind": "task",
        "status": "planned",
        "priority": "high",
        "due": "2026-09-01",
        "category": "Печать",
        "description": "Проверить драйвер и очередь",
    }
]


def test_export_csv_uses_excel_friendly_encoding_and_separator() -> None:
    output, filename = export_future_tasks(
        TASKS,
        "csv",
        today=date(2026, 8, 30),
    )

    assert filename == "myit-desk-future-2026-08-30.csv"
    content = output.getvalue().decode("utf-8-sig")
    assert "ID;Название;Тип;Статус;Приоритет;Срок;Категория;Описание" in content
    assert "42;Проверить принтер;task;planned;high;2026-09-01;Печать" in content


def test_export_xlsx_contains_task_table() -> None:
    output, filename = export_future_tasks(
        TASKS,
        "xlsx",
        today=date(2026, 8, 30),
    )

    assert filename == "myit-desk-future-2026-08-30.xlsx"
    workbook = load_workbook(BytesIO(output.getvalue()))
    worksheet = workbook["Будущие задачи"]
    assert worksheet.freeze_panes == "A2"
    assert worksheet["B2"].value == "Проверить принтер"
    assert worksheet["F2"].value == "2026-09-01"


def test_export_rejects_unknown_format() -> None:
    try:
        export_future_tasks(TASKS, "pdf")  # type: ignore[arg-type]
    except ValueError as exc:
        assert "csv и xlsx" in str(exc)
    else:
        raise AssertionError("ValueError was not raised")
