"""Список задач, фильтры и категории текущего пользователя"""

from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.models.entities import Category, Task
from app.schemas.data import (
    CategoryCreate,
    CategoryOut,
    Identifier,
    Prediction,
    TaskCreate,
    TaskOut,
    TaskPatch,
)
from app.services.auth import CurrentUser, DbSession, RedisClient
from app.services.prediction import get_task_duration_prediction

router = APIRouter(tags=["tasks"])


@router.post("/categories", status_code=201, response_model=CategoryOut)
async def add_category(data: CategoryCreate, db: DbSession, user: CurrentUser):
    category = Category(owner_id=user.id, name=data.name)
    db.add(category)
    try:
        await db.commit()
    except IntegrityError:
        raise HTTPException(409, "Category already exists") from None
    return category


@router.get("/categories", response_model=list[CategoryOut])
async def categories(db: DbSession, user: CurrentUser):
    query = (
        select(Category)
        .where(Category.owner_id == user.id)
        .order_by(Category.name)
    )
    return (await db.scalars(query)).all()


async def check_category_access(
    db: DbSession, user: CurrentUser, category_id: int | None
):
    if category_id is not None:
        category = await db.get(Category, category_id)
        if not category or category.owner_id != user.id:
            raise HTTPException(404, "Category not found")


async def get_user_task(
    task_id: Identifier, db: DbSession, user: CurrentUser
) -> Task:
    task = await db.scalar(
        select(Task).where(Task.id == task_id, Task.owner_id == user.id)
    )
    if not task:
        raise HTTPException(404, "Task not found")
    return task


UserTask = Annotated[Task, Depends(get_user_task)]


@router.post("/tasks", status_code=201, response_model=TaskOut)
async def create_task(data: TaskCreate, db: DbSession, user: CurrentUser):
    await check_category_access(db, user, data.category_id)
    task = Task(owner_id=user.id, **data.model_dump())
    db.add(task)
    await db.commit()
    return task


@router.get("/tasks", response_model=list[TaskOut])
async def tasks(
    db: DbSession,
    user: CurrentUser,
    completed: bool | None = None,
    category_id: Identifier | None = None,
    sort: Literal["priority", "due_at"] = "due_at",
    order: Literal["asc", "desc"] = "asc",
    page: int = Query(1, ge=1, le=2**31 - 1),
    size: int = Query(20, ge=1, le=100),
):
    query = select(Task).where(Task.owner_id == user.id)
    if completed is not None:
        query = query.where(
            Task.completed_at.is_not(None)
            if completed
            else Task.completed_at.is_(None)
        )
    if category_id is not None:
        query = query.where(Task.category_id == category_id)
    sort_column = {"priority": Task.priority, "due_at": Task.due_at}[sort]
    sort_direction = (
        sort_column.asc() if order == "asc" else sort_column.desc()
    )
    # Задачи без срока уводим в конец списка. Если значения совпали,
    # сортируем по id, чтобы задачи не прыгали между страницами.
    query = query.order_by(sort_direction.nulls_last(), Task.id)
    return (
        await db.scalars(query.offset((page - 1) * size).limit(size))
    ).all()


@router.get("/tasks/{task_id}", response_model=TaskOut)
async def get_task(task: UserTask):
    return task


@router.patch("/tasks/{task_id}", response_model=TaskOut)
async def edit_task(
    data: TaskPatch,
    task: UserTask,
    db: DbSession,
    user: CurrentUser,
    redis: RedisClient,
):
    await check_category_access(db, user, data.category_id)
    changes = data.model_dump(exclude_unset=True)
    completed = changes.pop("completed", None)
    is_status_changed = completed is not None and completed != task.completed
    # При повторном сохранении не затираем дату выполнения.
    if is_status_changed:
        task.completed_at = datetime.now(UTC) if completed else None
    for field, value in changes.items():
        setattr(task, field, value)
    await db.commit()
    if is_status_changed:
        await redis.publish(
            f"todo:{user.id}:status", f"{task.id}:{int(completed)}"
        )
    return task


@router.delete("/tasks/{task_id}", status_code=204)
async def delete_task(task: UserTask, db: DbSession):
    await db.delete(task)
    await db.commit()


@router.get("/tasks/{task_id}/prediction")
async def prediction(task: UserTask, db: DbSession) -> Prediction:
    return await get_task_duration_prediction(db, task)
