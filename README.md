# unn-2026-sklyarov-test

Учебный бот для заказа пиццы в Telegram. Пользователь выбирает пиццу, размер и напиток кнопками.
Диалог заказа хранит FSM aiogram в памяти процесса. Профиль пользователя и журнал апдейтов лежат в SQLite (`aiosqlite`). HTTP к Bot API ведёт aiogram.

Как самописные слои соотносятся с aiogram, разобрано в [docs/aiogram.md](docs/aiogram.md). Предыдущий шаг, свой asyncio без aiogram, описан в [docs/async.md](docs/async.md).

## Как устроен бот

```mermaid
flowchart LR
    main["__main__.amain"] --> SqliteStorage
    main --> Dispatcher
    main --> Bot
    Dispatcher --> start_polling
    start_polling --> Bot
    start_polling --> orderRouter
    Dispatcher --> fsm["MemoryStorage"]
    orderRouter --> fsm
    Dispatcher --> journal["JournalMiddleware"]
    journal --> SqliteStorage
```

- `bot/__main__.py` — `Bot` с `AiohttpSession` и `TelegramAPIServer.from_base(TELEGRAM_BASE_URL)`, `Dispatcher.start_polling`.
- `Dispatcher` — корневой роутер aiogram. Хранилище FSM — `MemoryStorage`. `SimpleEventIsolation` не даёт двум апдейтам одного пользователя в одном чате идти одновременно.
- `bot/handlers/order.py` — шаги заказа на декораторах `@router.message` и `@router.callback_query`. Клавиатуру собирает `InlineKeyboardBuilder`.
- `bot/states.py` — состояния `Order.pizza`, `Order.size`, `Order.drink`.
- `bot/middlewares.py` — на каждый апдейт пишет журнал и создаёт или обновляет профиль.
- `bot/storage.py` — абстрактный интерфейс `Storage` (async).
- `bot/sqlite_storage.py` — `Storage` на `aiosqlite` (WAL). При создании применяет `migrations/*.sql` один раз.

Шаги: выбор пиццы, размера, напитка, затем чек и сброс состояния. Обычное сообщение повторяет клавиатуру текущего шага. `/start` сбрасывает заказ и снова показывает пиццы. Следующее сообщение после чека начинает новый заказ. Незаконченный заказ не переживает перезапуск процесса.

## Переменные окружения

| Переменная          | Обязательная | Описание                                                        |
|---------------------|--------------|-----------------------------------------------------------------|
| `TELEGRAM_TOKEN`    | да           | Токен бота, выдаёт [@BotFather](https://t.me/BotFather)         |
| `TELEGRAM_BASE_URL` | да           | Адрес Bot API, например `https://api.telegram.org`              |
| `DATABASE_PATH`     | нет          | Файл SQLite. По умолчанию `database.sqlite` в текущем каталоге  |
| `MIGRATIONS_DIR`    | нет          | Каталог SQL-миграций. По умолчанию `migrations`                 |

## Запуск

Нужен [uv](https://docs.astral.sh/uv/).

```sh
make install   # установить зависимости (aiogram, aiosqlite, ruff, mypy)

# запустить бота
TELEGRAM_TOKEN=<токен> TELEGRAM_BASE_URL=https://api.telegram.org uv run python -m bot
```

Файл базы появляется рядом с каталогом `bot/`, в образ он не копируется. Остановка — `Ctrl+C`.

## Проверки

```sh
make check   # всё сразу: форматирование, линтер, типы, тесты
make test    # только тесты (unittest)
make ruff-cs-fix ruff-linter-fix   # автоисправление стиля и линтера
```

## Docker

При старте контейнера процесс создаёт `/data/database.sqlite`, если файла ещё нет, и выполняет SQL из `migrations/`. Повторный запуск не пересоздаёт таблицы.

```sh
make build
docker run --rm \
    -e TELEGRAM_TOKEN=<токен> \
    -e TELEGRAM_BASE_URL=https://api.telegram.org \
    -v pizza-data:/data \
    unn-2026-sklyarov-bot-test
```

Том на `/data` необязателен. С ним файл базы переживает перезапуск контейнера.
