"""Авторизация по токену. В Redis храним хеш токена и данные сессии."""

from hashlib import sha256
from secrets import token_hex
from typing import Annotated

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.models.entities import User
from app.schemas.data import Tokens

password_hasher = PasswordHash.recommended()
DbSession = Annotated[AsyncSession, Depends(get_db_session)]


async def get_redis(request: Request) -> Redis:
    return request.app.state.redis


RedisClient = Annotated[Redis, Depends(get_redis)]


def get_token_key(token_type: str, token: str) -> str:
    return f"todo:{token_type}:{sha256(token.encode()).hexdigest()}"


async def create_tokens(user: User, redis: Redis) -> Tokens:
    tokens = Tokens(access_token=token_hex(32), refresh_token=token_hex(32))
    session_data = f"{user.id}:{user.token_version}"
    async with redis.pipeline() as pipe:
        pipe.set(
            get_token_key("access", tokens.access_token), session_data, ex=900
        )
        pipe.set(
            get_token_key("refresh", tokens.refresh_token),
            session_data,
            ex=604800,
        )
        await pipe.execute()
    return tokens


async def get_user_by_session(
    session_data: str | None, db: AsyncSession
) -> User:
    if session_data:
        user_id, version = map(int, session_data.split(":"))
        user = await db.get(User, user_id)
        if user and user.token_version == version:
            return user
    raise HTTPException(401, "Invalid or expired token")


async def get_current_user(
    auth: Annotated[HTTPAuthorizationCredentials, Depends(HTTPBearer())],
    db: DbSession,
    redis: RedisClient,
) -> User:
    session_data = await redis.get(get_token_key("access", auth.credentials))
    return await get_user_by_session(session_data, db)


CurrentUser = Annotated[User, Depends(get_current_user)]
