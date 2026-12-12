"""Регистрация, логин, обновление токенов и смена пароля"""

from asyncio import to_thread

from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.models.entities import User
from app.schemas.data import (
    Credentials,
    PasswordChange,
    Refresh,
    Registration,
    Tokens,
)
from app.services.auth import (
    CurrentUser,
    DbSession,
    RedisClient,
    create_tokens,
    get_token_key,
    get_user_by_session,
    password_hasher,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", status_code=201)
async def register(data: Registration, db: DbSession) -> dict[str, int]:
    user = User(
        **data.model_dump(exclude={"password"}),
        password_hash=await to_thread(password_hasher.hash, data.password),
    )
    db.add(user)
    try:
        await db.commit()
    except IntegrityError:
        raise HTTPException(409, "Login already registered") from None
    return {"id": user.id}


@router.post("/login")
async def login(
    data: Credentials, db: DbSession, redis: RedisClient
) -> Tokens:
    user = await db.scalar(select(User).where(User.login == data.login))
    if not user or not await to_thread(
        password_hasher.verify, data.password, user.password_hash
    ):
        raise HTTPException(401, "Invalid credentials")
    return await create_tokens(user, redis)


@router.post("/refresh")
async def refresh(data: Refresh, db: DbSession, redis: RedisClient) -> Tokens:
    # Забираем refresh_token через GETDEL, чтобы не использовать его дважды.
    session_data = await redis.getdel(
        get_token_key("refresh", data.refresh_token)
    )
    user = await get_user_by_session(session_data, db)
    return await create_tokens(user, redis)


@router.put("/password", status_code=204)
async def change_password(
    data: PasswordChange, user: CurrentUser, db: DbSession
):
    if not await to_thread(
        password_hasher.verify, data.old_password, user.password_hash
    ):
        raise HTTPException(401, "Invalid password")
    user.password_hash = await to_thread(
        password_hasher.hash, data.new_password
    )
    # После смены пароля старые токены не должны проходить проверку.
    user.token_version += 1
    await db.commit()
