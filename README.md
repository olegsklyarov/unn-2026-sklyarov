# unn-2026-sklyarov-test

Учебный бот на aiogram 3. Сейчас он только запускает long polling и на сообщения не отвечает.

`Bot` читает токен и ходит в Bot API. `Dispatcher` пока без хендлеров. `start_polling` крутит `getUpdates`, пока процесс не остановят. Адрес API зашит в aiogram: `https://api.telegram.org`.

## Переменные окружения

| Переменная       | Обязательная | Описание                                                |
|------------------|--------------|---------------------------------------------------------|
| `TELEGRAM_TOKEN` | да           | Токен бота, выдаёт [@BotFather](https://t.me/BotFather) |

## Запуск

Нужен [uv](https://docs.astral.sh/uv/).

```sh
make install   # установить зависимости (aiogram, ruff)
make run       # запустить бота, переменные читаются из .env
```

Остановка — `Ctrl+C`.

## Проверки

```sh
make check                         # форматирование и линтер
make ruff-cs-fix ruff-linter-fix   # автоисправление стиля и линтера
```

## Docker

```sh
make build
docker run --rm \
    -e TELEGRAM_TOKEN=<токен> \
    unn-2026-sklyarov-bot-test
```
