# Контракт MyIT Desk API

Telegram-бот ожидает защищённый JSON API.

## Авторизация

Каждый запрос содержит заголовок:

```http
Authorization: Token <MYIT_DESK_API_TOKEN>
```

API должен передаваться только по HTTPS.

## Список задач

```http
GET /api/v1/tasks/?scope=active
GET /api/v1/tasks/?scope=today
GET /api/v1/tasks/?scope=overdue
```

Ответ может быть массивом задач или объектом с полем `results`.

Пример задачи:

```json
{
  "id": 42,
  "title": "Проверить принтер в бухгалтерии",
  "kind": "task",
  "status": "in_progress",
  "priority": "high",
  "due": "2026-08-20",
  "category": "Печать",
  "description": "Проверить драйвер и очередь печати"
}
```

## Создание задачи

```http
POST /api/v1/tasks/
Content-Type: application/json
```

Тело запроса:

```json
{
  "title": "Проверить принтер в бухгалтерии",
  "kind": "task",
  "priority": "high",
  "due": "2026-08-20"
}
```

Ответ содержит созданную задачу.

## Завершение задачи

```http
PATCH /api/v1/tasks/42/
Content-Type: application/json
```

Тело запроса:

```json
{
  "status": "completed"
}
```

## Поля первой версии

- `id` - числовой идентификатор
- `title` - название
- `kind` - request, task, idea или note
- `status` - текущий статус
- `priority` - low, normal, high или critical
- `due` - срок в формате YYYY-MM-DD или null
- `category` - категория или null
- `description` - описание или пустая строка
