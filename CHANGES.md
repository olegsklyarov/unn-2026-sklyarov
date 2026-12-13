# Changes

## Пустой long polling на дефолтах aiogram

Самописный бот заменён пустым long polling. `Bot` и `Dispatcher` создаются без явных аргументов, кроме токена. Адрес API пока зашитый `https://api.telegram.org`. Тесты, `tools/`, mypy и SQLite убраны.

## Явные аргументы и TELEGRAM_BASE_URL

Аргументы `Bot`, `AiohttpSession`, `Dispatcher` и `start_polling` записаны явно и равны прежним дефолтам. Адрес API берётся из `TELEGRAM_BASE_URL`. За что отвечает каждый аргумент, написано в docstring `main`.
