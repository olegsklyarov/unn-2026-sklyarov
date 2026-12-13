# unn-2026-sklyarov-test

Учебный бот на aiogram 3. На текстовое сообщение, включая команду, отвечает тем же текстом.

`Bot` читает токен и ходит в Bot API по адресу `TELEGRAM_BASE_URL`. `Dispatcher` подключает роутеры из `get_routers()` и сам хендлеров не содержит. `F.text` отбирает `Update`, у которого `message.text` не пустой. `message.answer` под капотом отправляет `sendMessage`. `start_polling` крутит `getUpdates`, пока процесс не остановят. Аргументы сессии, `Bot` и `start_polling` записаны явно и равны дефолтам библиотеки. Пояснения стоят рядом с аргументами в `bot/__main__.py`.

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

`uv` ставит зависимости при сборке образа. Контейнер запускает `python` из этого окружения.

Образ собирается под `linux/amd64`.

```sh
make build          # olegsklyarov/unn-sklyarov-bot:echo-aiogram
make push           # docker push того же образа; другой тег: make push TAG=v1
docker run --rm \
    -e TELEGRAM_TOKEN=<токен> \
    -e TELEGRAM_BASE_URL=https://api.telegram.org \
    olegsklyarov/unn-sklyarov-bot:echo-aiogram
```
