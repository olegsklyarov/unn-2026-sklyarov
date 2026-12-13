"""Пустой бот на aiogram. Long polling запущен, хендлеров нет.

Адрес Bot API берётся из TELEGRAM_BASE_URL. Аргументы Bot, Dispatcher
и start_polling записаны явно и равны дефолтам aiogram 3.34.
"""

import asyncio
import logging
import os

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.telegram import TelegramAPIServer
from aiogram.fsm.storage.memory import DisabledEventIsolation, MemoryStorage
from aiogram.fsm.strategy import FSMStrategy
from aiogram.utils.backoff import BackoffConfig


async def main() -> None:
    """Собрать Bot и Dispatcher с явными дефолтами и запустить long polling.

    AiohttpSession — HTTP-клиент Bot.

    api
        URL методов: ``{TELEGRAM_BASE_URL}/bot{token}/{method}``.
        Без этого аргумента сессия ходит на https://api.telegram.org.
    timeout
        Таймаут обычных методов, 60 секунд. Для getUpdates библиотека
        подставляет session.timeout + polling_timeout, здесь 70 секунд,
        чтобы клиент не оборвал long poll раньше Telegram.
    limit
        Потолок одновременных соединений aiohttp.

    Bot.default — DefaultBotProperties, дефолты исходящих сообщений:
    parse_mode, тихое сообщение, защита от копирования, превью ссылок.
    Все поля None. На polling не влияет.

    Dispatcher — корневой роутер. Хендлеров нет, middleware FSM всё равно
    ставится.

    storage
        MemoryStorage: FSM в памяти процесса.
    fsm_strategy
        USER_IN_CHAT: ключ состояния — пара пользователь и чат.
    events_isolation
        DisabledEventIsolation: апдейты одного пользователя не
        сериализуются. Вместе с handle_as_tasks два апдейта одного
        человека могут обрабатываться одновременно.
    disable_fsm
        False: middleware FSM включён, даже без состояний.
    fsm_key_on_sender_chat
        False: у сообщения от имени чата ключом остаётся пользователь,
        а не sender_chat.

    start_polling крутит getUpdates.

    polling_timeout
        Сколько секунд Telegram держит getUpdates. У start_polling
        дефолт 10, у внутреннего _listen_updates — 30; наружу уходит 10.
    handle_as_tasks
        True: апдейт уходит в asyncio.create_task, и цикл сразу просит
        следующий элемент. Следующий getUpdates начинается, как только
        пачка роздана в задачи, не дожидаясь хендлеров. При False на этом
        месте await, и следующий запрос ждёт конец обработки. Offset
        пишется после того, как потребитель забрал апдейт: при True это
        момент постановки задачи, до конца хендлера.
    backoff_config
        Пауза после сетевой ошибки или битого ответа: от 1 до 5 секунд,
        множитель 1.3, джиттер 0.1. Цикл не останавливается.
    allowed_updates
        Типы, на которые есть хендлеры. Встроенный обработчик update
        в список не входит. Без наших хендлеров список пустой: Bot API
        отдаёт все типы, кроме chat_member, message_reaction и
        message_reaction_count.
    handle_signals
        True: SIGINT и SIGTERM останавливают polling.
    close_bot_session
        True: после остановки закрыть aiohttp-сессию.
    tasks_concurrency_limit
        None: нет потолка на число хендлеров в полёте. Если задать число,
        семафор берётся до создания задачи, и при полной очереди цикл не
        дойдёт до следующего getUpdates.
    tasks_shutdown_timeout
        None: при остановке ждать все ещё идущие хендлеры без лимита
        времени, и только потом закрывать сессию.

    Не передаём proxy, json_loads и json_dumps у сессии, name у Dispatcher
    и лишние kwargs у start_polling. Такие kwargs попали бы в data хендлеров.
    """
    session = AiohttpSession(
        api=TelegramAPIServer.from_base(os.environ["TELEGRAM_BASE_URL"]),
        timeout=60.0,
        limit=100,
    )
    bot = Bot(
        token=os.environ["TELEGRAM_TOKEN"],
        session=session,
        default=DefaultBotProperties(),
    )
    dispatcher = Dispatcher(
        storage=MemoryStorage(),
        fsm_strategy=FSMStrategy.USER_IN_CHAT,
        events_isolation=DisabledEventIsolation(),
        disable_fsm=False,
        fsm_key_on_sender_chat=False,
    )
    await dispatcher.start_polling(
        bot,
        polling_timeout=10,
        handle_as_tasks=True,
        backoff_config=BackoffConfig(
            min_delay=1.0, max_delay=5.0, factor=1.3, jitter=0.1
        ),
        allowed_updates=dispatcher.resolve_used_update_types(),
        handle_signals=True,
        close_bot_session=True,
        tasks_concurrency_limit=None,
        tasks_shutdown_timeout=None,
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
