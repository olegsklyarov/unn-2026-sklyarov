# unn-2026-sklyarov-test

Учебный бот на aiogram 3. Собирает заказ: пицца, размер, напиток. Шаг диалога и поля заказа лежат в FSM, хранилище — `MemoryStorage` в памяти процесса.

`Bot` читает токен и ходит в Bot API по адресу `TELEGRAM_BASE_URL`. `Dispatcher` подключает роутеры из `get_routers()` и сам хендлеров не содержит. У каждого обработчика свой модуль в `bot/handlers/`. Роутер `start` стоит первым: `CommandStart` сбрасывает заказ с любого шага. `InlineKeyboardBuilder` собирает меню, одна кнопка в ряд, в `callback_data` уходит slug. `message.answer` под капотом отправляет `sendMessage`. `start_polling` крутит `getUpdates`, пока процесс не остановят. Аргументы сессии, `Bot` и `start_polling` записаны явно и равны дефолтам библиотеки. Пояснения стоят рядом с аргументами в `bot/__main__.py`.

Пока состояния нет или бот ждёт пиццу, обычное сообщение он пропускает. Меню пиццы приходит по `/start`: `CommandStart` сбрасывает заказ с любого шага. Дальше шаг меняет только inline-кнопка. Callback с пиццей записывает `type` и спрашивает размер, размер дописывает `size` и спрашивает напиток. Напиток, включая «Без напитка», дописывает `drink`, ставит состояние `finished` и присылает итог без клавиатуры. Чужой callback повторяет меню текущего шага и заказ не меняет. После итога новое меню даёт `/start`.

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

Локальный образ: `olegsklyarov/unn-sklyarov-bot:pizza-aiogram`. CI на push в `master` публикует `linux/amd64` в GHCR: `ghcr.io/olegsklyarov/unn-2026-sklyarov-test`.

```sh
make build          # платформа текущей машины
make build-amd64    # linux/amd64 для Docker Hub
make push           # amd64 и docker push; другой тег: make push TAG=v1
docker run --rm \
    -e TELEGRAM_TOKEN=<токен> \
    -e TELEGRAM_BASE_URL=https://api.telegram.org \
    olegsklyarov/unn-sklyarov-bot:pizza-aiogram
```
