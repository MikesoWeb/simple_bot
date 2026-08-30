import csv
from datetime import date
from io import BytesIO, StringIO
from typing import Any, Literal

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill


ExportFormat = Literal["csv", "xlsx"]

HEADERS = (
    "ID",
    "Название",
    "Тип",
    "Статус",
    "Приоритет",
    "Срок",
    "Категория",
    "Описание",
)


def _task_row(task: dict[str, Any]) -> tuple[Any, ...]:
    return (
        task.get("id", ""),
        task.get("title", ""),
        task.get("kind", ""),
        task.get("status", ""),
        task.get("priority", ""),
        task.get("due") or "",
        task.get("category") or "",
        task.get("description") or "",
    )


def export_future_tasks(
    tasks: list[dict[str, Any]],
    export_format: ExportFormat = "xlsx",
    today: date | None = None,
) -> tuple[BytesIO, str]:
    export_date = today or date.today()
    filename = f"myit-desk-future-{export_date.isoformat()}.{export_format}"

    if export_format == "csv":
        text_buffer = StringIO(newline="")
        writer = csv.writer(text_buffer, delimiter=";")
        writer.writerow(HEADERS)
        writer.writerows(_task_row(task) for task in tasks)
        binary_buffer = BytesIO(text_buffer.getvalue().encode("utf-8-sig"))
        binary_buffer.name = filename
        return binary_buffer, filename

    if export_format != "xlsx":
        raise ValueError("Поддерживаются только форматы csv и xlsx")

    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "Будущие задачи"
    worksheet.freeze_panes = "A2"
    worksheet.auto_filter.ref = f"A1:H{max(1, len(tasks) + 1)}"

    worksheet.append(HEADERS)
    for task in tasks:
        worksheet.append(_task_row(task))

    header_fill = PatternFill("solid", fgColor="1F4E78")
    for cell in worksheet[1]:
        cell.fill = header_fill
        cell.font = Font(color="FFFFFF", bold=True)
        cell.alignment = Alignment(horizontal="center")

    widths = (10, 38, 14, 16, 16, 14, 24, 48)
    for column, width in zip("ABCDEFGH", widths, strict=True):
        worksheet.column_dimensions[column].width = width

    for row in worksheet.iter_rows(min_row=2, min_col=2, max_col=8):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    binary_buffer = BytesIO()
    workbook.save(binary_buffer)
    binary_buffer.seek(0)
    binary_buffer.name = filename
    return binary_buffer, filename
