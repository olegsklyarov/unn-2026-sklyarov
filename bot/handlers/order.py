import contextlib
from collections.abc import Mapping

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardMarkup,
    Message,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder

from bot.states import Order

PIZZA_PROMPT = "Выберите пиццу"
SIZE_PROMPT = "Выберите размер"
DRINK_PROMPT = "Выберите напиток"

PIZZAS: tuple[tuple[str, str], ...] = (
    ("margherita", "Маргарита"),
    ("pepperoni", "Пепперони"),
    ("four_cheese", "Четыре сыра"),
    ("hawaiian", "Гавайская"),
    ("napoletano", "Неаполетано"),
)
SIZES: tuple[tuple[str, str], ...] = (
    ("small", "Маленькая (25 см)"),
    ("medium", "Средняя (33 см)"),
    ("large", "Большая (40 см)"),
)
DRINKS: tuple[tuple[str, str], ...] = (
    ("juice", "Сок"),
    ("mors", "Морс"),
    ("tea", "Чай"),
    ("cola", "Кола"),
    ("none", "Без напитка"),
)

_PIZZA_SLUGS = tuple(slug for slug, _label in PIZZAS)
_SIZE_SLUGS = tuple(slug for slug, _label in SIZES)
_DRINK_SLUGS = tuple(slug for slug, _label in DRINKS)


def create_order_router() -> Router:
    router = Router(name="order")

    @router.message(CommandStart(), F.from_user)
    async def command_start(message: Message, state: FSMContext) -> None:
        await _begin(message, state)

    @router.message(StateFilter(None), F.from_user)
    async def idle_message(message: Message, state: FSMContext) -> None:
        await _begin(message, state)

    @router.callback_query(StateFilter(None))
    async def idle_callback(callback: CallbackQuery, state: FSMContext) -> None:
        await _begin_callback(callback, state)

    @router.callback_query(Order.pizza, F.data.in_(_PIZZA_SLUGS))
    async def choose_pizza(callback: CallbackQuery, state: FSMContext) -> None:
        await _choose(callback, state, "type", Order.size, SIZE_PROMPT, SIZES)

    @router.message(Order.pizza)
    async def pizza_text(message: Message) -> None:
        await message.answer(PIZZA_PROMPT, reply_markup=_keyboard(PIZZAS))

    @router.callback_query(Order.pizza)
    async def pizza_other(callback: CallbackQuery) -> None:
        await _show_callback(callback, PIZZA_PROMPT, PIZZAS)

    @router.callback_query(Order.size, F.data.in_(_SIZE_SLUGS))
    async def choose_size(callback: CallbackQuery, state: FSMContext) -> None:
        await _choose(callback, state, "size", Order.drink, DRINK_PROMPT, DRINKS)

    @router.message(Order.size)
    async def size_text(message: Message) -> None:
        await message.answer(SIZE_PROMPT, reply_markup=_keyboard(SIZES))

    @router.callback_query(Order.size)
    async def size_other(callback: CallbackQuery) -> None:
        await _show_callback(callback, SIZE_PROMPT, SIZES)

    @router.callback_query(Order.drink, F.data.in_(_DRINK_SLUGS))
    async def choose_drink(callback: CallbackQuery, state: FSMContext) -> None:
        slug = callback.data
        if slug is None:
            return
        data = await state.update_data(drink=slug)
        await state.clear()
        await _show_callback(callback, _format_order(data), None)

    @router.message(Order.drink)
    async def drink_text(message: Message) -> None:
        await message.answer(DRINK_PROMPT, reply_markup=_keyboard(DRINKS))

    @router.callback_query(Order.drink)
    async def drink_other(callback: CallbackQuery) -> None:
        await _show_callback(callback, DRINK_PROMPT, DRINKS)

    return router


def _keyboard(options: tuple[tuple[str, str], ...]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for slug, label in options:
        builder.button(text=label, callback_data=slug)
    builder.adjust(1)
    return builder.as_markup()


async def _begin(message: Message, state: FSMContext) -> None:
    await state.set_data({})
    await state.set_state(Order.pizza)
    await message.answer(PIZZA_PROMPT, reply_markup=_keyboard(PIZZAS))


async def _begin_callback(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_data({})
    await state.set_state(Order.pizza)
    await _show_callback(callback, PIZZA_PROMPT, PIZZAS)


async def _choose(
    callback: CallbackQuery,
    state: FSMContext,
    key: str,
    next_state: State,
    prompt: str,
    options: tuple[tuple[str, str], ...],
) -> None:
    slug = callback.data
    if slug is None:
        return
    await state.update_data({key: slug})
    await state.set_state(next_state)
    await _show_callback(callback, prompt, options)


async def _show_callback(
    callback: CallbackQuery,
    text: str,
    options: tuple[tuple[str, str], ...] | None,
) -> None:
    markup = _keyboard(options) if options is not None else _empty_keyboard()
    with contextlib.suppress(TelegramBadRequest):
        await callback.answer()
    message = callback.message
    if isinstance(message, Message):
        try:
            await message.edit_text(text, reply_markup=markup)
        except TelegramBadRequest:
            await message.answer(
                text,
                reply_markup=_keyboard(options) if options is not None else None,
            )
        return
    bot = callback.bot
    if bot is None:
        return
    chat_id = message.chat.id if message is not None else callback.from_user.id
    await bot.send_message(
        chat_id,
        text,
        reply_markup=_keyboard(options) if options is not None else None,
    )


def _empty_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[])


def _format_order(order: Mapping[str, object]) -> str:
    return (
        "Заказ оформлен:\n"
        f"Пицца: {_label(PIZZAS, order.get('type'))}\n"
        f"Размер: {_label(SIZES, order.get('size'))}\n"
        f"Напиток: {_label(DRINKS, order.get('drink'))}"
    )


def _label(options: tuple[tuple[str, str], ...], slug: object) -> str:
    if not isinstance(slug, str):
        return ""
    for value, label in options:
        if value == slug:
            return label
    return slug
