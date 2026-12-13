"""Роутеры бота."""

from aiogram import Router

from bot.handlers.message_echo import router as message_echo_router


def get_routers() -> list[Router]:
    """Роутеры в порядке подключения к Dispatcher."""
    return [message_echo_router]
