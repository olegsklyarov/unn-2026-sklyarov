"""Echo любого текстового сообщения тем же текстом."""

from aiogram import F, Router
from aiogram.types import Message

router = Router()


# Аналог can_handle: в полученном Update проверяет, что message.text не пустой.
@router.message(F.text)
async def echo(message: Message) -> None:
    """Вернуть тот же текст.

    message.answer собирает метод SendMessage. await отправляет его:
    POST sendMessage.
    """
    await message.answer(message.text)
