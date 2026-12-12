"""Прогноз по времени выполнения предыдущих задач пользователя"""

from statistics import median

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.entities import Task
from app.schemas.data import Prediction


async def get_task_duration_prediction(
    db: AsyncSession, task: Task
) -> Prediction:
    # Сначала берём выполненные задачи из той же категории.
    completed_tasks_query = select(Task.created_at, Task.completed_at).where(
        Task.owner_id == task.owner_id,
        Task.id != task.id,
        Task.completed_at.is_not(None),
    )
    completed_tasks = (
        await db.execute(
            completed_tasks_query.where(Task.category_id == task.category_id)
        )
    ).all()
    # Если выполненных задач в категории нет, снимаем фильтр по категории.
    if not completed_tasks:
        completed_tasks = (await db.execute(completed_tasks_query)).all()
    task_durations = [
        (completed_at - created_at).total_seconds()
        for created_at, completed_at in completed_tasks
    ]
    return Prediction(
        seconds=median(task_durations) if task_durations else None,
        samples=len(task_durations),
    )
