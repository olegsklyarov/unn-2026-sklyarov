"""Пустой бот на aiogram. Long polling запущен, хендлеров нет."""

import asyncio
import logging
import os

from aiogram import Bot, Dispatcher


async def main() -> None:
    """Собрать Bot и Dispatcher и запустить long polling.

    Bot читает токен и сам создаёт HTTP-сессию на https://api.telegram.org.
    Dispatcher пока никуда не маршрутизирует апдейты.
    start_polling крутит getUpdates, пока процесс не остановят.
    """
    bot = Bot(token=os.environ["TELEGRAM_TOKEN"])
    dispatcher = Dispatcher()
    await dispatcher.start_polling(bot)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
