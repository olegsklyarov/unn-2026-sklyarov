from aiogram.fsm.state import State, StatesGroup


class Order(StatesGroup):
    pizza = State()
    size = State()
    drink = State()
