# unn-2026-sklyarov-test

Учебный бот для заказа пиццы в Telegram. Пользователь выбирает пиццу, размер и напиток кнопками.
Состояние заказа хранится в SQLite. Написан на Python с `asyncio`: HTTP к Telegram Bot API идёт через `aiohttp`, база — через `aiosqlite`.

## Как устроен бот

```mermaid
flowchart LR
    main["__main__.amain"] --> TelegramMessenger
    main --> SqliteStorage
    main --> Dispatcher
    main --> start_long_polling
    start_long_polling --> produce_updates
    start_long_polling --> consume_updates
    produce_updates -->|"get_updates"| TelegramMessenger
    produce_updates -->|"put"| Queue
    consume_updates -->|"get"| Queue
    consume_updates -->|"dispatch"| Dispatcher
    Dispatcher -->|"читает state"| SqliteStorage
    Dispatcher -->|"can_handle / handle"| Handler
    Handler -->|"send_message / answer_callback_query"| TelegramMessenger
    Handler -->|"пользователь и заказ"| SqliteStorage
```

- `bot/messenger.py` — абстрактный интерфейс `Messenger` (async).
- `bot/telegram_messenger.py` — реализация `Messenger` для Telegram Bot API на `aiohttp.ClientSession`.
- `bot/storage.py` — абстрактный интерфейс `Storage` (async).
- `bot/sqlite_storage.py` — реализация `Storage` на `aiosqlite` (WAL). При создании применяет `migrations/*.sql`.
- `bot/long_polling.py` — producer–consumer: `produce_updates` только вызывает `getUpdates` и кладёт апдейты в `asyncio.Queue`; `consume_updates` диспатчит из очереди. Следующий long poll не ждёт HTTP к пользователю. `offset` — ACK для Telegram после успешного `put` (at-most-once с момента постановки в очередь). Запрашивает `message` и `callback_query`.
- `bot/dispatcher.py` — цепочка обязанностей. Статус пользователя читается один раз перед проходом по обработчикам.
  `HandlerStatus.STOP` обрывает проход. Апдейты одного `telegram_user_id` сериализуются локом, чтобы не гонять `state`/`order`.
- `bot/handlers/` — обработчики, порядок в `get_handlers()`:
  - `update_logger.py` — пишет весь update в `telegram_updates` и передаёт дальше;
  - `ensure_user.py` — создаёт или обновляет пользователя и передаёт дальше;
  - `pizza_type.py` — выбор пиццы, а после `finished` начало нового заказа;
  - `pizza_size.py` — выбор размера;
  - `pizza_drink.py` — выбор напитка и итог заказа.

Независимые вызовы Bot API внутри шага (`deleteMessage`, `sendMessage`, `answerCallbackQuery`) идут параллельно после записи заказа в SQLite.

Шаги заказа: `waiting_for_pizza_type` → `waiting_for_pizza_size` → `waiting_for_drink` → `finished`.
Обычное сообщение повторяет клавиатуру текущего шага. Текст `/start` сбрасывает заказ и снова показывает пиццы. Следующее событие после `finished` начинает новый заказ.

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
make install   # установить зависимости (aiohttp, aiosqlite, ruff, mypy)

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
