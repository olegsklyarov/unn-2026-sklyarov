# Переход на aiogram

Самописный слой бота повторял механизмы [aiogram 3.34](https://docs.aiogram.dev/en/latest/): приём апдейтов, маршрутизацию, блокировку одного пользователя, шаги диалога, HTTP к Bot API и сборку клавиатуры. Ниже по слоям: что было написано вручную, какой механизм aiogram стоит на этом месте и чем они отличаются.

Сценарий для пользователя тот же: пицца, размер, напиток, чек. `/start` начинает заказ заново, чужой ввод повторяет меню текущего шага.

## Приём апдейтов

**Как было.** `bot/long_polling.py`: `produce_updates` вызывал `getUpdates` и клал апдейты в `asyncio.Queue`, `consume_updates` забирал их и на каждый создавал задачу. `offset` сдвигался после `put`. Ошибка сети ждала 5 секунд и повторяла запрос. Таймаут long poll был 30 секунд.

**Как стало.** `Dispatcher.start_polling`. Параметр `handle_as_tasks=True` стоит по умолчанию: библиотека сама забирает апдейты и обрабатывает каждый в отдельной задаче, не дожидаясь конца хендлера перед следующим `getUpdates`. В `bot/__main__.py` передан `polling_timeout=30`.

**Разница.** Своего цикла, очереди и ручного `offset` больше нет. Повтор при обрыве сети, подтверждение апдейта Telegram и список типов (`message`, `callback_query` по зарегистрированным хендлерам) делает aiogram. Остановка по `Ctrl+C` останавливает polling и закрывает сессию бота.

## Маршрутизация

**Как было.** `bot/dispatcher.py` шёл по списку `Handler`. У каждого были `can_handle` и `handle`. `HandlerStatus.STOP` обрывал цепочку, `CONTINUE` пускал следующий. Порядок задавал `get_handlers()`: журнал, профиль, пицца, размер, напиток.

**Как стало.** Декораторы на роутере в `bot/handlers/order.py`: `@router.message` и `@router.callback_query`. Фильтры — `CommandStart`, `StateFilter`, `F.data.in_` и `F.from_user`. Роутер создаётся функцией `create_order_router()` и подключается к диспетчеру через `include_router`.

**Разница.** Первый совпавший хендлер выигрывает, флаг «продолжить цепочку» не нужен. Условие стоит над функцией, а не в отдельном `can_handle`. `/start` с аргументом (`/start payload`) тоже сбрасывает заказ: это делает фильтр `CommandStart`. Раньше сравнивалась точная строка `"/start"`.

## Один пользователь

**Как было.** В своём диспетчере на каждый `telegram_user_id` был `asyncio.Lock`. Второй апдейт того же человека ждал, пока первый допишет шаг. Разные люди шли параллельно.

**Как стало.** `Dispatcher(..., events_isolation=SimpleEventIsolation())`. Изоляция — часть FSM: лок берётся на ключ «бот + чат + пользователь» и держится на время хендлера.

**Разница.** По умолчанию у диспетчера `DisabledEventIsolation`, то есть лока нет. Без `SimpleEventIsolation` два быстрых нажатия одного человека снова прочитали бы один шаг и затёрли друг друга. Чужие апдейты по-прежнему обрабатываются одновременно, потому что long polling запускает их отдельными задачами.

## Диалог

**Как было.** Шаг — строка в колонке `users.state`: `waiting_for_pizza_type`, `waiting_for_pizza_size`, `waiting_for_drink`, `finished`. Состав заказа — JSON в `users.order`. Диспетчер читал строку один раз на апдейт и передавал её в хендлеры. Запись переживала перезапуск процесса.

**Как стало.** `StatesGroup` в `bot/states.py`: `Order.pizza`, `Order.size`, `Order.drink`. Состав заказа лежит в данных `FSMContext` (`update_data` / `get_data`). Хранилище — `MemoryStorage`. После выбора напитка хендлер форматирует чек и вызывает `state.clear()`. Следующее событие видит пустое состояние и снова показывает пиццы.

**Разница.** Отдельного шага `finished` нет: чек уже отправлен, состояние сброшено. Незаконченный заказ пропадает при перезапуске процесса. Профиль пользователя и таблица `telegram_updates` остаются в SQLite. Колонки `state` и `order` убирает миграция `migrations/03-users-profile.sql`.

## Исходящий Bot API

**Как было.** `bot/messenger.py` описывал методы, `bot/telegram_messenger.py` сам делал `POST` через `aiohttp` на `{base}/bot{token}/{method}` и проверял поле `ok`. На шаге заказа `notify` параллельно вызывал `deleteMessage`, `answerCallbackQuery` и `sendMessage`.

**Как стало.** `Bot` и `AiohttpSession`. Адрес Bot API задаётся так: `TelegramAPIServer.from_base(TELEGRAM_BASE_URL)`. Хендлер отвечает методами события: `message.answer`, `message.edit_text`, `callback.answer`.

**Разница.** Ручных HTTP-запросов и обёртки над ответом Bot API нет. Сессию и разбор ошибок ведёт aiogram. Кнопки текущего шага меняются правкой того же сообщения (`edit_text`), а не удалением и новым `sendMessage`. Ошибка `TelegramBadRequest` на правке или на `callback.answer` не роняет хендлер: шаг к этому моменту уже записан в FSM.

## Входящий update

**Как было.** Апдейт был `dict`. `bot/telegram_update.py` доставал из него пользователя, `chat_id`, `callback_data` и id сообщения серией проверок `isinstance`.

**Как стало.** aiogram разбирает JSON в `Update`, `Message` и `CallbackQuery` до хендлера. Хендлер принимает уже эти типы.

**Разница.** Своих функций разбора нет. Нет пользователя в сообщении — фильтр `F.from_user` не пускает хендлер заказа, а журнал апдейт всё равно записывает.

## Клавиатура

**Как было.** `bot/catalog.py` собирал словарь `{"inline_keyboard": [[{"text", "callback_data"}]]}`. Подходящий slug искала функция `choice`.

**Как стало.** Тексты шагов и пары slug/подпись живут в `bot/handlers/order.py` рядом с хендлерами. Разметку собирает `InlineKeyboardBuilder`: `button(text=..., callback_data=slug)` и `adjust(1)`. Допустимые slug проверяет фильтр `F.data.in_`.

**Разница.** `catalog.py` удалён. Данные меню остаются кодом бота, сборка разметки — библиотечная. Чужой `callback_data` не проходит фильтр шага и попадает в хендлер, который повторяет текущее меню.

## Журнал и профиль

**Как было.** `UpdateLoggerHandler` и `EnsureUserHandler` стояли в начале цепочки и возвращали `CONTINUE`. Они не выбирали шаг заказа, но были такими же `Handler`, как выбор пиццы.

**Как стало.** `JournalMiddleware` зарегистрирован как outer middleware на `dp.update` и выполняется после `UserContextMiddleware`. На каждый апдейт он пишет строку в `telegram_updates`. Пользователя берёт из `data["event_from_user"]`: этот ключ кладёт aiogram, своего разбора `message` и `callback_query` нет. Если пользователя нет, ключ пуст и профиль не пишется. Время по-прежнему даёт `Clock` из контекста диспетчера, чтобы тесты подставляли свои часы.

**Разница.** Журнал и профиль не участвуют в выборе хендлера. Хендлеры заказа в SQLite не ходят: шаг и состав заказа читает и пишет только FSM.

## Что удалено

- `bot/dispatcher.py`
- `bot/long_polling.py`
- `bot/messenger.py`
- `bot/telegram_messenger.py`
- `bot/telegram_update.py`
- `bot/catalog.py`
- `bot/handlers/handler.py`, `reply.py`, `ensure_user.py`, `update_logger.py`, `pizza_type.py`, `pizza_size.py`, `pizza_drink.py`

Вместе с `Messenger` ушёл неиспользуемый `send_sticker`. Прямой зависимости от `aiohttp` в проекте нет: её приносит aiogram.

## Что видно студенту на боте

Меню и чек те же. Два отличия от самописной версии:

- незаконченный заказ не лежит в SQLite и не переживает перезапуск процесса;
- `/start` с payload тоже начинает заказ сначала.
