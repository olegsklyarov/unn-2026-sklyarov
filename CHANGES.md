# Changes

## Список хендлеров перед polling

Перед `start_polling` в лог уровня debug пишутся роутеры, события, функции и выражение фильтра (`F.text`, сравнения, комбинации). Разбор в `bot/log_handlers.py`.

## Echo текстовых сообщений

Текстовое сообщение, включая команду, возвращается тем же текстом. Роутер подключается через `include_routers(*get_routers())`.

Изучен Open-Closed Principle из SOLID. Новый хендлер добавляется своим модулем и строкой в `get_routers`. Long polling в `bot/__main__.py` не переписывается.

Уже есть:

- [x] диспатчер / роутер / magic filters (ранее dispatcher → handlers)
- [x] метод HTTP `sendMessage` (под капотом `message.answer`)

## Без FSM, комментарии у аргументов, Python в контейнере

Аргументы FSM у `Dispatcher` убраны: бот их не использует. Пояснения к аргументам стоят рядом с вызовами. В образе `uv` остаётся только на сборке, `CMD` запускает `python` из venv. Удалён `docs/async.md`.

Уже есть:

- [x] HTTPS-запрос на `TELEGRAM_BASE_URL`
- [x] метод Telegram Bot API `getUpdates`, параметры: `offset`, `timeout`, `allowed_updates`, `limit` (default)
- [x] асинхронное получение и обработка событий через `handle_as_tasks` (не классический pub-sub / producer-consumer, но решает ту же задачу)
- [x] диспатчер (без хендлеров)

## Явные аргументы и TELEGRAM_BASE_URL

Аргументы `Bot`, `AiohttpSession`, `Dispatcher` и `start_polling` записаны явно и равны прежним дефолтам. Адрес API берётся из `TELEGRAM_BASE_URL`. За что отвечает каждый аргумент, написано в docstring `main`.

## Пустой long polling на дефолтах aiogram

Самописный бот заменён пустым long polling. `Bot` и `Dispatcher` создаются без явных аргументов, кроме токена. Адрес API пока зашитый `https://api.telegram.org`. Тесты, `tools/`, mypy и SQLite убраны.
