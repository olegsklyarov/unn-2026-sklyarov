# Changes

Каждая запись — снимок на указанном коммите. Более новые записи выше.

## Заказ пиццы на FSM

Echo заменён сценарием заказа: пицца, размер, напиток. Тексты и slug те же, что у бота в master. Шаг и поля заказа (`type`, `size`, `drink`) хранит FSM в `MemoryStorage`. `SimpleEventIsolation` ставит замок на ключ пользователя: его апдейты обрабатываются по очереди, апдейты разных пользователей — параллельно (`handle_as_tasks`). Профиль пользователя и журнал апдейтов не ведутся.

Каждый обработчик — свой роутер в `bot/handlers/`: `start`, `choose_pizza`, `choose_size`, `choose_drink`. Роутер `start` подключён первым. Фильтр `CommandStart` сбрасывает заказ из любого шага, в том числе у `/start` с аргументом и `/start@бот`. Остальные сообщения бот пропускает: меню шага повторяет только чужой callback. После `finished` новое меню даёт `/start`. Клавиатура текущего шага удаляется сразу после нажатия.

На callback `asyncio.gather` параллельно вызывает методы Telegram Bot API `deleteMessage`, `answerCallbackQuery` и `sendMessage`. Ошибки `deleteMessage` и `answerCallbackQuery` глушатся: шаг заказа от этого не встаёт. Клавиатуру собирает `InlineKeyboardBuilder`, одна кнопка в ряд. Дефолтный тег образа — `pizza-aiogram`.

Уже есть:

- [x] FSM, состояния `waiting_for_pizza_type`, `waiting_for_pizza_size`, `waiting_for_drink`, `finished`
- [x] хранилище `MemoryStorage`
- [x] inline-клавиатура средствами aiogram
- [x] методы Telegram Bot API `deleteMessage`, `answerCallbackQuery`, `sendMessage`
- [x] параллельные запросы через `asyncio.gather`
- [x] сериализация апдейтов одного пользователя (`SimpleEventIsolation`); остальные обрабатываются параллельно (`handle_as_tasks`)

## Образ в Docker Hub (`87ad2d3`)

`make push` собирает `linux/amd64` и публикует `olegsklyarov/unn-sklyarov-bot`. `make build` собирает под текущую машину.

## Список хендлеров перед polling (`92e8054`)

Перед `start_polling` в лог уровня debug пишутся роутеры, события, функции и выражение фильтра (`F.text`, сравнения, комбинации). Разбор в `bot/log_handlers.py`.

## Echo текстовых сообщений (`3a41459`)

Текстовое сообщение, включая команду, возвращается тем же текстом. Роутер подключается через `include_routers(*get_routers())`.

Изучен Open-Closed Principle из SOLID. Новый хендлер добавляется своим модулем и строкой в `get_routers`. Long polling в `bot/__main__.py` не переписывается.

Уже есть:

- [x] диспатчер / роутер / magic filters (ранее dispatcher → handlers)
- [x] метод HTTP `sendMessage` (под капотом `message.answer`)

## Без FSM, комментарии у аргументов, Python в контейнере (`86a3656`)

Аргументы FSM у `Dispatcher` убраны: бот их не использует. Пояснения к аргументам стоят рядом с вызовами. В образе `uv` остаётся только на сборке, `CMD` запускает `python` из venv. Удалён `docs/async.md`.

Уже есть:

- [x] HTTPS-запрос на `TELEGRAM_BASE_URL`
- [x] метод Telegram Bot API `getUpdates`, параметры: `offset`, `timeout`, `allowed_updates`, `limit` (default)
- [x] асинхронное получение и обработка событий через `handle_as_tasks` (не классический pub-sub / producer-consumer, но решает ту же задачу)
- [x] диспатчер (без хендлеров)

## Явные аргументы и TELEGRAM_BASE_URL (`d0c16dd`)

Аргументы `Bot`, `AiohttpSession`, `Dispatcher` и `start_polling` записаны явно и равны прежним дефолтам. Адрес API берётся из `TELEGRAM_BASE_URL`. За что отвечает каждый аргумент, написано в docstring `main`.

## Пустой long polling на дефолтах aiogram (`c8887d7`)

Самописный бот заменён пустым long polling. `Bot` и `Dispatcher` создаются без явных аргументов, кроме токена. Адрес API пока зашитый `https://api.telegram.org`. Тесты, `tools/`, mypy и SQLite убраны.
