import asyncio
import logging
import os

from aiogram import Bot, Dispatcher
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.telegram import TelegramAPIServer
from aiogram.fsm.storage.memory import MemoryStorage, SimpleEventIsolation

from bot.clock import Clock, SystemClock
from bot.handlers import create_order_router
from bot.middlewares import JournalMiddleware
from bot.sqlite_storage import SqliteStorage
from bot.storage import Storage

logger = logging.getLogger(__name__)


def create_dispatcher(db: Storage, clock: Clock) -> Dispatcher:
    dispatcher = Dispatcher(
        storage=MemoryStorage(),
        events_isolation=SimpleEventIsolation(),
        db=db,
        clock=clock,
    )
    dispatcher.update.outer_middleware(JournalMiddleware())
    dispatcher.include_router(create_order_router())
    return dispatcher


async def amain() -> None:
    clock: Clock = SystemClock()
    db = await SqliteStorage.create(
        path=os.environ.get("DATABASE_PATH", "database.sqlite"),
        migrations_dir=os.environ.get("MIGRATIONS_DIR", "migrations"),
    )
    dispatcher = create_dispatcher(db, clock)
    session = AiohttpSession(
        api=TelegramAPIServer.from_base(os.environ["TELEGRAM_BASE_URL"])
    )
    bot = Bot(token=os.environ["TELEGRAM_TOKEN"], session=session)
    try:
        await dispatcher.start_polling(bot, polling_timeout=30)
    finally:
        await db.aclose()
    logger.info("Bye!")


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s.%(msecs)03d %(message)s",
        datefmt="%H:%M:%S",
    )
    try:
        asyncio.run(amain())
    except KeyboardInterrupt:
        logger.info("Bye!")


if __name__ == "__main__":
    main()
