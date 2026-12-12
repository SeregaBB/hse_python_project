"""Валидация полей запроса и форматы ответов API"""

from datetime import datetime
from typing import Annotated, Literal, Self

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)
]
Title = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
]
Password = Annotated[str, Field(min_length=8, max_length=128, pattern=r"\S")]
Identifier = Annotated[int, Field(gt=0, le=2**63 - 1)]
Priority = Annotated[int, Field(strict=True, ge=1, le=5)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Credentials(Input):
    login: Name
    password: Password


class Registration(Credentials):
    first_name: Name
    last_name: Name


class PasswordChange(Input):
    old_password: Password
    new_password: Password


class Refresh(Input):
    refresh_token: str = Field(pattern=r"^[a-f0-9]{64}$")


class Tokens(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class CategoryCreate(Input):
    name: Name


class CategoryOut(CategoryCreate):
    id: int


class TaskCreate(Input):
    title: Title
    description: str = Field(default="", max_length=5000)
    category_id: Identifier | None = Field(default=None, strict=True)
    priority: Priority = 3
    due_at: AwareDatetime | None = None


class TaskPatch(Input):
    title: Title | None = None
    description: str | None = Field(default=None, max_length=5000)
    category_id: Identifier | None = Field(default=None, strict=True)
    priority: Priority | None = None
    due_at: AwareDatetime | None = None
    completed: bool | None = Field(default=None, strict=True)

    @model_validator(mode="after")
    def check_task_fields(self) -> Self:
        # Через null можно сбросить только категорию и срок выполнения.
        if not self.model_fields_set:
            raise ValueError("No changes supplied")
        for field in self.model_fields_set - {"category_id", "due_at"}:
            if getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self


class TaskOut(TaskCreate):
    id: int
    created_at: datetime
    completed_at: datetime | None
    completed: bool


class Prediction(BaseModel):
    seconds: float | None
    samples: int


class Theme(Input):
    theme: Literal["light", "dark"]
