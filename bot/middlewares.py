from collections.abc import Awaitable, Callable
from typing import Any, cast

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Update, User

from bot.clock import Clock
from bot.storage import Storage


class JournalMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        if isinstance(event, Update):
            db = cast(Storage, data["db"])
            clock = cast(Clock, data["clock"])
            await db.add_update(
                event.model_dump(mode="json", exclude_none=True),
                clock.now(),
            )
            user = data.get("event_from_user")
            if isinstance(user, User):
                await _upsert(db, user, clock)
        return await handler(event, data)


async def _upsert(db: Storage, user: User, clock: Clock) -> None:
    now = clock.now()
    if await db.get_user(user.id) is None:
        await db.create_user(
            telegram_user_id=user.id,
            telegram_first_name=user.first_name,
            telegram_last_name=user.last_name,
            telegram_username=user.username,
            created_at=now,
            updated_at=now,
        )
        return
    await db.update_profile(
        telegram_user_id=user.id,
        telegram_first_name=user.first_name,
        telegram_last_name=user.last_name,
        telegram_username=user.username,
        updated_at=now,
    )
