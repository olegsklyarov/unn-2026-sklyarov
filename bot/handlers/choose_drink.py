"""Callback напитка. Только состояние waiting_for_drink.

Magic filter берёт только callback с message, bot и slug из меню напитка.
Валидный slug, включая none, дописывает drink, ставит finished и шлёт итог
без клавиатуры. Чужой callback хендлер не берёт.
"""

from aiogram import F, Router
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery

from bot.catalog import DRINKS, PIZZAS, SIZES
from bot.next_prompt import next_prompt
from bot.states import OrderState

router = Router()

_PIZZA = dict(PIZZAS)
_SIZE = dict(SIZES)
_DRINK = dict(DRINKS)


@router.callback_query(
    StateFilter(OrderState.waiting_for_drink),
    F.message,
    F.bot,
    F.data.in_(_DRINK),
)
async def choose_drink(callback: CallbackQuery, state: FSMContext) -> None:
    """Дописать drink, закрыть заказ и прислать итог."""
    order = await state.update_data(drink=callback.data)
    await state.set_state(OrderState.finished)
    await next_prompt(
        callback,
        "Заказ оформлен:\n"
        f"Пицца: {_PIZZA[order['type']]}\n"
        f"Размер: {_SIZE[order['size']]}\n"
        f"Напиток: {_DRINK[order['drink']]}",
    )
