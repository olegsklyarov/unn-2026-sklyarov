"""Состояния заказа. Хранит их MemoryStorage на Dispatcher."""

from aiogram.fsm.state import State, StatesGroup


class OrderState(StatesGroup):
    """Шаги диалога. Имена совпадают с состояниями бота в master."""

    waiting_for_pizza_type = State()
    waiting_for_pizza_size = State()
    waiting_for_drink = State()
    finished = State()
