"""Сброс заказа командой /start из любого состояния.

CommandStart узнаёт /start, /start@бот и /start с аргументом.
Роутер подключается первым, чтобы команда не ушла в меню текущего шага.
"""

from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from bot.catalog import PIZZA_PROMPT, PIZZAS
from bot.states import OrderState
from bot.utils import menu_keyboard

router = Router()


@router.message(CommandStart())
async def start(message: Message, state: FSMContext) -> None:
    """Очистить заказ и показать меню пиццы."""
    await state.set_state(OrderState.waiting_for_pizza_type)
    await state.set_data({})
    await message.answer(PIZZA_PROMPT, reply_markup=menu_keyboard(PIZZAS))
