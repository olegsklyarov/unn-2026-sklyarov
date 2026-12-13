"""Меню заказа: тексты и slug кнопок.

Slug уходит в callback_data и в данные FSM (type, size, drink).
"""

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
