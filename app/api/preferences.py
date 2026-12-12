"""Светлая и тёмная темы в профиле пользователя"""

from fastapi import APIRouter

from app.schemas.data import Theme
from app.services.auth import CurrentUser, DbSession

router = APIRouter(prefix="/me", tags=["preferences"])


@router.get("/theme")
async def get_theme(user: CurrentUser) -> Theme:
    return Theme(theme=user.theme)


@router.put("/theme")
async def set_theme(data: Theme, db: DbSession, user: CurrentUser) -> Theme:
    user.theme = data.theme
    await db.commit()
    return data
