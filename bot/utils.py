"""Сборка inline-клавиатуры меню."""

from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def menu_keyboard(
    options: tuple[tuple[str, str], ...],
) -> InlineKeyboardMarkup:
    """Одна кнопка в ряд. callback_data — slug варианта."""
    builder = InlineKeyboardBuilder()
    for slug, label in options:
        builder.button(text=label, callback_data=slug)
    builder.adjust(1)
    return builder.as_markup()
