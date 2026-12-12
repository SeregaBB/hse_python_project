"""Подключение к SQLite. На каждый запрос создаём отдельную сессию."""

from fastapi import Request
from sqlalchemy import event
from sqlalchemy.ext.asyncio import create_async_engine


def create_db_engine(path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{path}")

    @event.listens_for(engine.sync_engine, "connect")
    def enable_foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")

    return engine


async def get_db_session(request: Request):
    async with request.app.state.sessions() as db:
        yield db
