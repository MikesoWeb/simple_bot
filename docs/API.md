# Контракт MyIT Desk API

Telegram-бот ожидает защищённый JSON API. Каждый запрос содержит заголовок:

```http
Authorization: Token <MYIT_DESK_API_TOKEN>
```

API должен передаваться только по HTTPS.

## Список задач

```http
GET /api/v1/tasks/?scope=active
GET /api/v1/tasks/?scope=today
GET /api/v1/tasks/?scope=overdue
GET /api/v1/tasks/?scope=future
```

`future` возвращает невыполненные задачи, у которых срок строго позже текущей
даты. Рекомендуемый порядок: сначала ближайший срок, затем приоритет и ID.

Ответ может быть массивом задач или объектом с полем `results`.

```json
{
  "id": 42,
  "title": "Проверить принтер в бухгалтерии",
  "kind": "task",
  "status": "planned",
  "priority": "high",
  "due": "2026-09-20",
  "category": "Печать",
  "description": "Проверить драйвер и очередь печати"
}
```

## Создание задачи

```http
POST /api/v1/tasks/
Content-Type: application/json
```

```json
{
  "title": "Проверить принтер в бухгалтерии",
  "kind": "task",
  "priority": "high",
  "due": "2026-09-20"
}
```

## Завершение задачи

```http
PATCH /api/v1/tasks/42/
Content-Type: application/json
```

```json
{
  "status": "completed"
}
```

## Поля первой версии API

- `id` - числовой идентификатор;
- `title` - название;
- `kind` - request, task, idea или note;
- `status` - текущий статус;
- `priority` - low, normal, high или critical;
- `due` - срок в формате YYYY-MM-DD или null;
- `category` - категория или null;
- `description` - описание или пустая строка.
