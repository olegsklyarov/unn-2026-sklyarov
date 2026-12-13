"""Бот на aiogram. Long polling и заказ пиццы на FSM.

Адрес Bot API берётся из TELEGRAM_BASE_URL. Аргументы сессии, Bot
и start_polling записаны явно и равны дефолтам aiogram 3.34.
Состояние диалога и поля заказа лежат в MemoryStorage.
"""

import asyncio
import logging
import os

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.telegram import TelegramAPIServer
from aiogram.fsm.storage.memory import MemoryStorage, SimpleEventIsolation
from aiogram.utils.backoff import BackoffConfig

from bot.handlers import get_routers
from bot.log_handlers import log_handlers


async def main() -> None:
    """Собрать Bot и Dispatcher и запустить long polling."""
    session = AiohttpSession(
        # {TELEGRAM_BASE_URL}/bot{token}/{method}. Без аргумента сессия
        # ходит на https://api.telegram.org.
        api=TelegramAPIServer.from_base(os.environ["TELEGRAM_BASE_URL"]),
        # Таймаут обычных методов, 60 секунд. Для getUpdates библиотека
        # подставляет timeout + polling_timeout (здесь 70), чтобы клиент
        # не оборвал long poll раньше Telegram.
        timeout=60.0,
        # Потолок одновременных соединений aiohttp.
        limit=100,
    )
    bot = Bot(
        token=os.environ["TELEGRAM_TOKEN"],
        session=session,
        # Дефолты исходящих сообщений: parse_mode, тихое сообщение,
        # защита от копирования, превью ссылок. Все поля None.
        # На polling не влияет.
        default=DefaultBotProperties(),
    )
    dispatcher = Dispatcher(
        # Состояние FSM и словарь заказа в памяти процесса.
        # После остановки бота незавершённый заказ пропадает.
        storage=MemoryStorage(),
        # Замок на ключ FSM (пользователь в чате). Апдейты одного
        # пользователя идут по очереди, чужие — параллельно: polling
        # с handle_as_tasks отдаёт каждый апдейт в свою задачу.
        events_isolation=SimpleEventIsolation(),
    )
    # Диспетчер раздаёт апдейт роутерам. Роутер отбирает событие magic filter-ом.
    # Хендлеров на самом Dispatcher нет.
    dispatcher.include_routers(*get_routers())
    log_handlers(dispatcher)
    await dispatcher.start_polling(
        bot,
        # Сколько секунд Telegram держит getUpdates. У start_polling
        # дефолт 10, у внутреннего _listen_updates — 30; наружу уходит 10.
        polling_timeout=10,
        # True: апдейт уходит в asyncio.create_task, и цикл сразу просит
        # следующий элемент. Следующий getUpdates начинается, как только
        # пачка роздана в задачи, не дожидаясь хендлеров. При False на этом
        # месте await, и следующий запрос ждёт конец обработки. Offset
        # пишется после того, как потребитель забрал апдейт: при True это
        # момент постановки задачи, до конца хендлера.
        handle_as_tasks=True,
        # Пауза после сетевой ошибки или битого ответа: от 1 до 5 секунд,
        # множитель 1.3, джиттер 0.1. Цикл не останавливается.
        backoff_config=BackoffConfig(
            min_delay=1.0, max_delay=5.0, factor=1.3, jitter=0.1
        ),
        # Типы, на которые есть хендлеры. Встроенный обработчик update
        # в список не входит. Сценарий заказа даёт message и callback_query.
        allowed_updates=dispatcher.resolve_used_update_types(),
        # SIGINT и SIGTERM останавливают polling.
        handle_signals=True,
        # После остановки закрыть aiohttp-сессию.
        close_bot_session=True,
        # Нет потолка на число хендлеров в полёте. Если задать число,
        # семафор берётся до создания задачи, и при полной очереди цикл
        # не дойдёт до следующего getUpdates.
        tasks_concurrency_limit=None,
        # При остановке ждать все ещё идущие хендлеры без лимита времени,
        # и только потом закрывать сессию.
        tasks_shutdown_timeout=None,
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG)
    asyncio.run(main())
