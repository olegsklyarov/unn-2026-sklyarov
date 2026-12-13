# unn-2026-sklyarov-test

Учебный бот на aiogram 3. Сейчас он только запускает long polling и на сообщения не отвечает.

`Bot` читает токен и ходит в Bot API по адресу `TELEGRAM_BASE_URL`. `Dispatcher` пока без хендлеров. `start_polling` крутит `getUpdates`, пока процесс не остановят. Аргументы записаны явно и равны дефолтам библиотеки. За что они отвечают, написано в docstring `main` в `bot/__main__.py`.

## Переменные окружения

| Переменная          | Обязательная | Описание                                                |
|---------------------|--------------|---------------------------------------------------------|
| `TELEGRAM_TOKEN`    | да           | Токен бота, выдаёт [@BotFather](https://t.me/BotFather) |
| `TELEGRAM_BASE_URL` | да           | Адрес Bot API, например `https://api.telegram.org`      |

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
    -e TELEGRAM_BASE_URL=https://api.telegram.org \
    unn-2026-sklyarov-bot-test
```
