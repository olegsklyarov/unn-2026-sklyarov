"""Роутеры бота. В каждом файле один обработчик."""

from aiogram import Router

from bot.handlers.choose_drink import router as choose_drink_router
from bot.handlers.choose_pizza import router as choose_pizza_router
from bot.handlers.choose_size import router as choose_size_router
from bot.handlers.start import router as start_router


def get_routers() -> list[Router]:
    """Роутеры в порядке подключения к Dispatcher.

    start первый: CommandStart без фильтра состояния сбрасывает заказ.
    Другие сообщения бот не обрабатывает, шаг идёт только по inline-кнопке.
    """
    return [
        start_router,
        choose_pizza_router,
        choose_size_router,
        choose_drink_router,
    ]
