import json
import os
from typing import Any

import aiosqlite

from bot.storage import Storage, User


class SqliteStorage(Storage):
    def __init__(self, connection: aiosqlite.Connection) -> None:
        self._connection = connection

    @classmethod
    async def create(cls, path: str, migrations_dir: str) -> SqliteStorage:
        parent = os.path.dirname(path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        connection = await aiosqlite.connect(path)
        connection.row_factory = aiosqlite.Row
        await connection.execute("PRAGMA journal_mode=WAL")
        storage = cls(connection)
        await storage._migrate(migrations_dir)
        return storage

    async def aclose(self) -> None:
        await self._connection.close()

    async def add_update(self, update: dict[str, Any], created_at: int) -> None:
        await self._connection.execute(
            'INSERT INTO telegram_updates (created_at, "update") VALUES (?, ?)',
            (created_at, json.dumps(update, ensure_ascii=False)),
        )
        await self._connection.commit()

    async def get_user(self, telegram_user_id: int) -> User | None:
        cursor = await self._connection.execute(
            """
            SELECT id, telegram_user_id, telegram_first_name, telegram_last_name,
                   telegram_username, created_at, updated_at
            FROM users
            WHERE telegram_user_id = ?
            """,
            (telegram_user_id,),
        )
        row = await cursor.fetchone()
        if row is None:
            return None
        return _user_from_row(row)

    async def create_user(
        self,
        telegram_user_id: int,
        telegram_first_name: str,
        telegram_last_name: str | None,
        telegram_username: str | None,
        created_at: int,
        updated_at: int,
    ) -> User:
        await self._connection.execute(
            """
            INSERT INTO users (
                telegram_user_id, telegram_first_name, telegram_last_name,
                telegram_username, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                telegram_user_id,
                telegram_first_name,
                telegram_last_name,
                telegram_username,
                created_at,
                updated_at,
            ),
        )
        await self._connection.commit()
        user = await self.get_user(telegram_user_id)
        if user is None:
            raise RuntimeError("created user is missing")
        return user

    async def update_profile(
        self,
        telegram_user_id: int,
        telegram_first_name: str,
        telegram_last_name: str | None,
        telegram_username: str | None,
        updated_at: int,
    ) -> None:
        await self._connection.execute(
            """
            UPDATE users
            SET telegram_first_name = ?,
                telegram_last_name = ?,
                telegram_username = ?,
                updated_at = ?
            WHERE telegram_user_id = ?
            """,
            (
                telegram_first_name,
                telegram_last_name,
                telegram_username,
                updated_at,
                telegram_user_id,
            ),
        )
        await self._connection.commit()

    async def _migrate(self, migrations_dir: str) -> None:
        # 03-users-profile.sql удаляет колонки и повторно не выполняется.
        await self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                name TEXT PRIMARY KEY
            )
            """
        )
        cursor = await self._connection.execute("SELECT name FROM schema_migrations")
        applied = {str(row[0]) for row in await cursor.fetchall()}
        names = sorted(
            name for name in os.listdir(migrations_dir) if name.endswith(".sql")
        )
        for name in names:
            if name in applied:
                continue
            with open(os.path.join(migrations_dir, name), encoding="utf-8") as sql_file:
                await self._connection.executescript(sql_file.read())
            await self._connection.execute(
                "INSERT INTO schema_migrations (name) VALUES (?)",
                (name,),
            )
            await self._connection.commit()


def _user_from_row(row: aiosqlite.Row) -> User:
    return User(
        id=_cell_int(row, "id"),
        telegram_user_id=_cell_int(row, "telegram_user_id"),
        telegram_first_name=_cell_str(row, "telegram_first_name"),
        telegram_last_name=_cell_optional_str(row, "telegram_last_name"),
        telegram_username=_cell_optional_str(row, "telegram_username"),
        created_at=_cell_int(row, "created_at"),
        updated_at=_cell_int(row, "updated_at"),
    )


def _cell(row: aiosqlite.Row, name: str) -> object:
    return row[name]


def _cell_int(row: aiosqlite.Row, name: str) -> int:
    return int(str(_cell(row, name)))


def _cell_str(row: aiosqlite.Row, name: str) -> str:
    return str(_cell(row, name))


def _cell_optional_str(row: aiosqlite.Row, name: str) -> str | None:
    value = _cell(row, name)
    if value is None:
        return None
    return str(value)
