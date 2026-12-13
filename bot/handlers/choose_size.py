"""Callback размера. Только состояние waiting_for_pizza_size.

Magic filter берёт только callback с message, bot и slug из меню размера.
Чужой callback хендлер не берёт.
"""

from aiogram import F, Router
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery

from bot.catalog import DRINK_PROMPT, DRINKS, SIZES
from bot.next_prompt import next_prompt
from bot.states import OrderState
from bot.utils import menu_keyboard

router = Router()


@router.callback_query(
    StateFilter(OrderState.waiting_for_pizza_size),
    F.message,
    F.bot,
    F.data.in_({slug for slug, _label in SIZES}),
)
async def choose_size(callback: CallbackQuery, state: FSMContext) -> None:
    """Дописать size к заказу и перейти к напитку."""
    await state.set_state(OrderState.waiting_for_drink)
    await state.update_data(size=callback.data)
    await next_prompt(callback, DRINK_PROMPT, menu_keyboard(DRINKS))
