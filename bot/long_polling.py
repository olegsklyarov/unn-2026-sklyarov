import asyncio
import logging

from bot.dispatcher import Dispatcher
from bot.messenger import Messenger

RETRY_DELAY = 5

logger = logging.getLogger(__name__)


async def poll_once(dispatcher: Dispatcher, messenger: Messenger, offset: int) -> int:
    updates = await messenger.get_updates(
        offset=offset,
        limit=10,
        timeout=30,
        allowed_updates=["message", "callback_query"],
    )
    next_offset = offset
    for update in updates:
        next_offset = max(next_offset, update["update_id"] + 1)
    if updates:
        await asyncio.gather(*(dispatcher.dispatch(update) for update in updates))
    return next_offset


async def start_long_polling(dispatcher: Dispatcher, messenger: Messenger) -> None:
    offset = 0
    while True:
        try:
            offset = await poll_once(dispatcher, messenger, offset)
        except Exception:
            logger.exception("Polling failed, retrying in %s s", RETRY_DELAY)
            await asyncio.sleep(RETRY_DELAY)
