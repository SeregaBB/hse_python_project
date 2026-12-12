"""Создание и редактирование задач, фильтры, права доступа и прогноз"""

import sqlite3


def test_task_crud(api):
    title = "Задача '); DROP TABLE tasks; --"
    response = api.post("/tasks", json={"title": title})
    assert response.status_code == 201
    url = f"/tasks/{response.json()['id']}"
    task = api.get(url).json()
    assert task["title"] == title and not task["completed"]
    patch = {
        "title": "Другое",
        "description": "Описание",
        "priority": 5,
        "completed": True,
    }
    updated = api.patch(url, json=patch).json()
    assert patch.items() <= updated.items()
    assert (
        api.patch(url, json={"completed": True}).json()["completed_at"]
        == updated["completed_at"]
    )
    assert api.get(url).json() == updated
    assert (
        api.patch(url, json={"completed": False}).json()["completed_at"]
        is None
    )
    assert api.delete(url).status_code == 204
    assert api.get(url).status_code == 404
    assert api.get("/tasks").json() == []


def test_task_filters_sorting_and_pagination(api):
    category = {"name": "Работа"}
    assert api.post("/categories", json=category).status_code == 201
    assert api.post("/categories", json=category).status_code == 409
    assert api.get("/categories").json() == [dict(id=1, **category)]
    for i, date in enumerate(
        [None, "2027-01-02T00:00:00Z", "2027-01-01T22:00:00+03:00"], 1
    ):
        assert (
            api.post(
                "/tasks",
                json={
                    "title": str(i),
                    "priority": i,
                    "due_at": date,
                    "category_id": 1 if i < 3 else None,
                },
            ).status_code
            == 201
        )
    api.patch("/tasks/2", json={"completed": True})

    def get_task_ids(**params):
        return [t["id"] for t in api.get("/tasks", params=params).json()]

    assert get_task_ids() == [3, 2, 1]
    assert get_task_ids(order="desc") == [2, 3, 1]
    assert get_task_ids(sort="priority") == [1, 2, 3]
    assert get_task_ids(sort="priority", order="desc", size=2, page=2) == [1]
    assert get_task_ids(page=4, size=1) == []
    assert get_task_ids(category_id=1) == [2, 1]
    assert get_task_ids(completed=True) == [2]
    assert get_task_ids(completed=False, category_id=1) == [1]
    api.patch("/tasks/2", json={"category_id": None, "due_at": None})
    assert get_task_ids(category_id=1) == [1]
    assert api.get("/tasks/2").json()["due_at"] is None


def test_user_task_access(api, signup):
    api.post("/categories", json={"name": "Личное"})
    api.post("/tasks", json={"title": "Приватная", "category_id": 1})
    api.headers.update(signup("other"))
    assert api.get("/tasks").json() == api.get("/categories").json() == []
    assert (
        api.post(
            "/tasks", json={"title": "Новая", "category_id": 1}
        ).status_code
        == 404
    )
    assert api.get("/tasks/1").status_code == 404
    assert api.get("/tasks/1/prediction").status_code == 404
    assert api.patch("/tasks/1", json={"completed": True}).status_code == 404
    assert api.delete("/tasks/1").status_code == 404
    api.post("/tasks", json={"title": "Новая"})
    assert api.patch("/tasks/2", json={"category_id": 1}).status_code == 404


def test_task_validation(api):
    assert api.post("/categories", json={"name": "  "}).status_code == 422
    assert api.post("/tasks", json={}).status_code == 422
    assert (
        api.post(
            "/tasks", json={"title": "a" * 200, "priority": 1}
        ).status_code
        == 201
    )
    for invalid in [
        {"title": " "},
        {"title": "a" * 201},
        {"priority": 0},
        {"priority": 6},
        {"category_id": -1},
        {"description": "a" * 5001},
        {"owner_id": 2},
        {"due_at": "2026-10-10"},
        {"priority": True},
    ]:
        assert (
            api.post("/tasks", json={"title": "t", **invalid}).status_code
            == 422
        )
        assert api.patch("/tasks/1", json=invalid).status_code == 422
    for invalid in [
        {},
        {"completed": 1},
        {"title": None},
        {"priority": None},
    ]:
        assert api.patch("/tasks/1", json=invalid).status_code == 422
    for query in [
        "size=101",
        "page=0",
        "sort=bad",
        "order=bad",
        "completed=nope",
        "category_id=-1",
    ]:
        assert api.get("/tasks?" + query).status_code == 422
    assert api.get("/tasks/9223372036854775808").status_code == 422


def test_task_duration_prediction(api, tmp_path, signup):
    api.post("/categories", json={"name": "A"})
    for n in range(4):
        api.post(
            "/tasks",
            json={"title": str(n), "category_id": 1 if n < 3 else None},
        )
    url = "/tasks/1/prediction"
    assert api.get(url).json() == {"samples": 0, "seconds": None}
    # Подставляем даты руками, чтобы не ждать выполнения задач в тесте.
    with sqlite3.connect(tmp_path / "test.db") as db:
        db.execute("""UPDATE tasks SET created_at='2026-01-01 00:00:00',
                completed_at=datetime('2026-01-01', '+' || id || ' minutes')
                    WHERE id > 1""")
    assert api.get(url).json() == {"samples": 2, "seconds": 150}
    api.patch("/tasks/4", json={"completed": False})
    assert api.get("/tasks/4/prediction").json() == {
        "samples": 2,
        "seconds": 150,
    }
    api.headers.update(signup("other"))
    api.post("/tasks", json={"title": "Нет истории"})
    assert api.get("/tasks/5/prediction").json()["samples"] == 0
