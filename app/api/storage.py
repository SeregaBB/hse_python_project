"""Выгрузка задач и категорий пользователя в WebDAV"""

import httpx
from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.core import config
from app.models.entities import Category, Task
from app.schemas.data import CategoryOut, TaskOut
from app.services.auth import CurrentUser, DbSession

router = APIRouter(tags=["storage"])


@router.put("/storage/tasks", status_code=204)
async def save_tasks(db: DbSession, user: CurrentUser):
    if not config.WEBDAV_URL:
        raise HTTPException(503, "WebDAV not configured")
    tasks = await db.scalars(select(Task).where(Task.owner_id == user.id))
    categories = await db.scalars(
        select(Category).where(Category.owner_id == user.id)
    )
    payload = {
        "tasks": [
            TaskOut.model_validate(task, from_attributes=True).model_dump(
                mode="json"
            )
            for task in tasks
        ],
        "categories": [
            CategoryOut.model_validate(
                category, from_attributes=True
            ).model_dump()
            for category in categories
        ],
    }
    url = f"{config.WEBDAV_URL.rstrip('/')}/tasks-{user.id}.json"
    try:
        async with httpx.AsyncClient(
            auth=(config.WEBDAV_USER, config.WEBDAV_PASSWORD)
        ) as client:
            response = await client.put(url, json=payload)
            response.raise_for_status()
    except httpx.HTTPError:
        raise HTTPException(502, "WebDAV upload failed") from None
