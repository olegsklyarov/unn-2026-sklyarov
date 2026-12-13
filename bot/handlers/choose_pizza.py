"""Callback выбора пиццы, пока состояния нет или бот ждёт тип.

Magic filter берёт только callback с message, bot и slug из меню пиццы.
Чужой callback хендлер не берёт.
"""

from aiogram import F, Router
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery

from bot.catalog import PIZZAS, SIZE_PROMPT, SIZES
from bot.next_prompt import next_prompt
from bot.states import OrderState
from bot.utils import menu_keyboard

router = Router()


@router.callback_query(
    StateFilter(None, OrderState.waiting_for_pizza_type),
    F.message,
    F.bot,
    F.data.in_({slug for slug, _label in PIZZAS}),
)
async def choose_pizza(callback: CallbackQuery, state: FSMContext) -> None:
    """Записать type и перейти к размеру."""
    await state.set_state(OrderState.waiting_for_pizza_size)
    await state.set_data({"type": callback.data})
    await next_prompt(callback, SIZE_PROMPT, menu_keyboard(SIZES))
