# Контракт MyIT Desk API

Telegram-бот ожидает защищённый JSON API по HTTPS. Каждый запрос содержит:

```http
Authorization: Token <MYIT_DESK_API_TOKEN>
```

## Список задач

```http
GET /api/v1/tasks/?scope=active
GET /api/v1/tasks/?scope=today
GET /api/v1/tasks/?scope=overdue
GET /api/v1/tasks/?scope=critical
```

`critical` возвращает невыполненные задачи с приоритетом `critical`.
Рекомендуемый порядок: сначала просроченные, затем ближайший срок и ID.

Ответ может быть массивом или объектом с полем `results`.

```json
{
  "id": 42,
  "title": "Проверить доступность сервера",
  "kind": "task",
  "status": "in_progress",
  "priority": "critical",
  "due": "2026-08-30",
  "category": "Инфраструктура",
  "description": "Проверить узел и зафиксировать результат"
}
```

## Создание задачи

```http
POST /api/v1/tasks/
Content-Type: application/json
```

## Завершение задачи

```http
PATCH /api/v1/tasks/42/
Content-Type: application/json

{"status":"completed"}
```

Повторные запросы для POST и PATCH клиентом не выполняются.

## Проверка доступности

```http
GET /api/v1/health/
```

Успешный ответ означает, что API готов принимать запросы. Эндпоинт не должен
возвращать сведения о конфигурации, токенах, базе данных или внутренних узлах.
