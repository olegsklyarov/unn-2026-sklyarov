import unittest

from fake import Fake, coro

from bot.dispatcher import Dispatcher
from bot.long_polling import poll_once
from bot.messenger import Messenger


class PollOnceTest(unittest.IsolatedAsyncioTestCase):
    async def test_single_update_dispatches_and_advances_offset(self) -> None:
        update = {
            "update_id": 2026,
            "message": {
                "message_id": 1,
                "chat": {"id": 1, "type": "private"},
                "text": "Hello world",
            },
        }
        requested = []
        dispatched = []

        async def fake_get_updates(**params):
            requested.append(params)
            return [update]

        messenger: Messenger = Fake({"get_updates": fake_get_updates})
        dispatcher: Dispatcher = Fake({"dispatch": coro(dispatched.append)})

        next_offset = await poll_once(dispatcher, messenger, offset=0)

        self.assertEqual(
            requested,
            [
                {
                    "offset": 0,
                    "limit": 10,
                    "timeout": 30,
                    "allowed_updates": ["message", "callback_query"],
                }
            ],
        )
        self.assertEqual(dispatched, [update])
        self.assertEqual(next_offset, 2027)

    async def test_empty_updates_does_not_dispatch(self) -> None:
        dispatched = []
        messenger: Messenger = Fake({"get_updates": coro(lambda **_: [])})
        dispatcher: Dispatcher = Fake({"dispatch": coro(dispatched.append)})

        next_offset = await poll_once(dispatcher, messenger, offset=0)

        self.assertEqual(dispatched, [])
        self.assertEqual(next_offset, 0)

    async def test_unordered_update_ids_uses_max_offset(self) -> None:
        # Сначала больший id, потом меньший — без max offset стал бы 51.
        update_high = {"update_id": 100, "message": {"text": "first"}}
        update_low = {"update_id": 50, "message": {"text": "second"}}
        dispatched = []
        messenger: Messenger = Fake(
            {"get_updates": coro(lambda **_: [update_high, update_low])}
        )
        dispatcher: Dispatcher = Fake({"dispatch": coro(dispatched.append)})

        next_offset = await poll_once(dispatcher, messenger, offset=0)

        self.assertCountEqual(dispatched, [update_high, update_low])
        self.assertEqual(next_offset, 101)
