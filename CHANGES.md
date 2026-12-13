# Changes

## Пустой long polling на дефолтах aiogram

Самописный бот заменён пустым long polling. `Bot` и `Dispatcher` создаются без явных аргументов, кроме токена. Адрес API пока зашитый `https://api.telegram.org`. Тесты, `tools/`, mypy и SQLite убраны.
