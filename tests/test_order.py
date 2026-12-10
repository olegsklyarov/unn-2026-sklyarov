import os
import sqlite3
import tempfile
import unittest
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from aiogram import Bot
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.fsm.storage.base import StorageKey
from aiogram.methods import AnswerCallbackQuery, EditMessageText, SendMessage
from aiogram.methods.base import TelegramMethod, TelegramType
from aiogram.types import Chat, Message

from bot.__main__ import create_dispatcher
from bot.clock import Clock
from bot.handlers.order import DRINK_PROMPT, PIZZA_PROMPT, SIZE_PROMPT
from bot.sqlite_storage import SqliteStorage
from bot.states import Order

MIGRATIONS = str(Path(__file__).resolve().parents[1] / "migrations")
USER = {
    "id": 7,
    "is_bot": False,
    "first_name": "Ivan",
    "last_name": "Petrov",
    "username": "ivan",
}
SUMMARY = "Заказ оформлен:\nПицца: Пепперони\nРазмер: Большая (40 см)\nНапиток: Кола"


class IncrementalClock(Clock):
    def __init__(self) -> None:
        self._now = 1_000

    def now(self) -> int:
        self._now += 10
        return self._now


class RecordingSession(AiohttpSession):
    def __init__(self) -> None:
        super().__init__()
        self.methods: list[TelegramMethod[Any]] = []

    async def make_request(
        self,
        bot: Bot,  # noqa: ARG002
        method: TelegramMethod[TelegramType],
        timeout: int | None = None,  # noqa: ARG002
    ) -> TelegramType:
        self.methods.append(method)
        if isinstance(method, SendMessage):
            return _message(method.chat_id, method.text)
        if isinstance(method, EditMessageText):
            chat_id = method.chat_id if isinstance(method.chat_id, int) else 0
            return _message(chat_id, method.text or "")
        if isinstance(method, AnswerCallbackQuery):
            return True
        raise AssertionError(type(method).__name__)


def _message(chat_id: int, text: str) -> Message:
    return Message(
        message_id=1,
        date=datetime.fromtimestamp(1_700_000_000, UTC),
        chat=Chat(id=chat_id, type="private"),
        text=text,
    )


def _text(
    update_id: int, text: str, user: dict[str, Any] | None = None
) -> dict[str, Any]:
    return {
        "update_id": update_id,
        "message": {
            "message_id": update_id,
            "date": 1_700_000_000,
            "from": USER if user is None else user,
            "chat": {"id": 7, "type": "private"},
            "text": text,
        },
    }


def _callback(update_id: int, data: str) -> dict[str, Any]:
    return {
        "update_id": update_id,
        "callback_query": {
            "id": f"cb-{update_id}",
            "from": USER,
            "chat_instance": "ci",
            "data": data,
            "message": {
                "message_id": 1,
                "date": 1_700_000_000,
                "chat": {"id": 7, "type": "private"},
                "text": "menu",
            },
        },
    }


def _visible(methods: list[TelegramMethod[Any]]) -> list[str]:
    texts: list[str] = []
    for method in methods:
        if (
            isinstance(method, (SendMessage, EditMessageText))
            and method.text is not None
        ):
            texts.append(method.text)
    return texts


class OrderFlowTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self._tmp.name, "database.sqlite")
        self.storage = await SqliteStorage.create(self.path, MIGRATIONS)
        self.dispatcher = create_dispatcher(self.storage, IncrementalClock())
        self.session = RecordingSession()
        self.bot = Bot(token="42:TEST", session=self.session)

    async def asyncTearDown(self) -> None:
        await self.bot.session.close()
        await self.storage.aclose()
        self._tmp.cleanup()

    async def _state(self) -> str | None:
        return await self.dispatcher.storage.get_state(
            StorageKey(bot_id=self.bot.id, chat_id=7, user_id=7)
        )

    async def _data(self) -> dict[str, Any]:
        return await self.dispatcher.storage.get_data(
            StorageKey(bot_id=self.bot.id, chat_id=7, user_id=7)
        )

    async def test_order_flow(self) -> None:
        await self.dispatcher.feed_raw_update(self.bot, _text(1, "привет"))
        created = await self.storage.get_user(7)
        self.assertEqual(await self._state(), Order.pizza.state)
        self.assertEqual(await self._data(), {})

        await self.dispatcher.feed_raw_update(self.bot, _callback(2, "pepperoni"))
        self.assertEqual(await self._state(), Order.size.state)
        self.assertEqual(await self._data(), {"type": "pepperoni"})

        await self.dispatcher.feed_raw_update(self.bot, _callback(3, "large"))
        self.assertEqual(await self._state(), Order.drink.state)
        self.assertEqual(await self._data(), {"type": "pepperoni", "size": "large"})

        await self.dispatcher.feed_raw_update(self.bot, _callback(4, "cola"))
        finished = await self.storage.get_user(7)
        self.assertIsNone(await self._state())
        self.assertEqual(await self._data(), {})

        await self.dispatcher.feed_raw_update(self.bot, _text(5, "ещё"))
        restarted = await self.storage.get_user(7)
        self.assertEqual(await self._state(), Order.pizza.state)
        self.assertEqual(await self._data(), {})

        assert created is not None
        assert finished is not None
        assert restarted is not None
        self.assertEqual(created.telegram_first_name, "Ivan")
        self.assertEqual(created.telegram_last_name, "Petrov")
        self.assertEqual(created.telegram_username, "ivan")
        self.assertEqual(restarted.created_at, created.created_at)
        self.assertGreater(restarted.updated_at, created.updated_at)
        self.assertEqual(
            _visible(self.session.methods),
            [PIZZA_PROMPT, SIZE_PROMPT, DRINK_PROMPT, SUMMARY, PIZZA_PROMPT],
        )
        answered = [
            method.callback_query_id
            for method in self.session.methods
            if isinstance(method, AnswerCallbackQuery)
        ]
        self.assertEqual(answered, ["cb-2", "cb-3", "cb-4"])
        with sqlite3.connect(self.path) as connection:
            logged = connection.execute(
                "SELECT COUNT(*) FROM telegram_updates"
            ).fetchone()
        connection.close()
        assert logged is not None
        self.assertEqual(logged[0], 5)

    async def test_start_resets_after_pepperoni(self) -> None:
        await self.dispatcher.feed_raw_update(self.bot, _text(1, "/start"))
        await self.dispatcher.feed_raw_update(self.bot, _callback(2, "pepperoni"))
        await self.dispatcher.feed_raw_update(self.bot, _text(3, "/start payload"))
        user = await self.storage.get_user(7)

        assert user is not None
        self.assertEqual(await self._state(), Order.pizza.state)
        self.assertEqual(await self._data(), {})
        self.assertEqual(
            _visible(self.session.methods),
            [PIZZA_PROMPT, SIZE_PROMPT, PIZZA_PROMPT],
        )

    async def test_unknown_callback_repeats_current_menu(self) -> None:
        await self.dispatcher.feed_raw_update(self.bot, _text(1, "привет"))
        await self.dispatcher.feed_raw_update(self.bot, _callback(2, "cola"))

        self.assertEqual(await self._state(), Order.pizza.state)
        self.assertEqual(await self._data(), {})
        self.assertEqual(_visible(self.session.methods), [PIZZA_PROMPT, PIZZA_PROMPT])

    async def test_callback_creates_user_without_optional_names(self) -> None:
        await self.dispatcher.feed_raw_update(
            self.bot,
            {
                "update_id": 1,
                "callback_query": {
                    "id": "cb-1",
                    "from": {"id": 8, "is_bot": False, "first_name": "Anna"},
                    "chat_instance": "ci",
                    "data": "pepperoni",
                    "message": {
                        "message_id": 1,
                        "date": 1_700_000_000,
                        "chat": {"id": 8, "type": "private"},
                        "text": "menu",
                    },
                },
            },
        )
        user = await self.storage.get_user(8)

        assert user is not None
        self.assertEqual(user.telegram_first_name, "Anna")
        self.assertIsNone(user.telegram_last_name)
        self.assertIsNone(user.telegram_username)

    async def test_profile_update_keeps_created_at(self) -> None:
        await self.dispatcher.feed_raw_update(self.bot, _text(1, "привет"))
        created = await self.storage.get_user(7)
        await self.dispatcher.feed_raw_update(
            self.bot,
            _text(
                2,
                "ещё",
                {"id": 7, "is_bot": False, "first_name": "Ilya", "username": "ilya"},
            ),
        )
        updated = await self.storage.get_user(7)

        assert created is not None
        assert updated is not None
        self.assertEqual(updated.telegram_first_name, "Ilya")
        self.assertIsNone(updated.telegram_last_name)
        self.assertEqual(updated.telegram_username, "ilya")
        self.assertEqual(updated.created_at, created.created_at)
        self.assertGreater(updated.updated_at, created.updated_at)


class JournalTest(unittest.IsolatedAsyncioTestCase):
    async def test_update_without_user_is_still_logged(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        path = os.path.join(tmp.name, "database.sqlite")
        storage = await SqliteStorage.create(path, MIGRATIONS)
        dispatcher = create_dispatcher(storage, IncrementalClock())
        session = RecordingSession()
        bot = Bot(token="42:TEST", session=session)
        try:
            await dispatcher.feed_raw_update(
                bot,
                {
                    "update_id": 9,
                    "message": {
                        "message_id": 9,
                        "date": 1_700_000_000,
                        "chat": {"id": 7, "type": "private"},
                        "text": "без автора",
                    },
                },
            )
            with sqlite3.connect(path) as connection:
                logged = connection.execute(
                    "SELECT COUNT(*) FROM telegram_updates"
                ).fetchone()
            connection.close()
        finally:
            await bot.session.close()
            await storage.aclose()
            tmp.cleanup()

        assert logged is not None
        self.assertEqual(logged[0], 1)
