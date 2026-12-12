"""От регистрации до удаления задачи. Запросы уходят в API в Docker."""

from uuid import uuid4

import httpx


def test_task_lifecycle():
    credentials = {"login": uuid4().hex, "password": uuid4().hex}
    with httpx.Client(
        trust_env=False, base_url="http://127.0.0.1:8000"
    ) as api:
        profile = dict(first_name="Test", last_name="E2E", **credentials)
        assert api.post("/auth/register", json=profile).status_code == 201
        tokens = (
            api.post("/auth/login", json=credentials).raise_for_status().json()
        )
        api.headers["Authorization"] = "Bearer " + tokens["access_token"]
        category = (
            api.post("/categories", json={"name": "Учёба"})
            .raise_for_status()
            .json()
        )
        data = {
            "title": "Сдать проект",
            "category_id": category["id"],
            "priority": 5,
        }
        task = api.post("/tasks", json=data).raise_for_status().json()
        url = f"/tasks/{task['id']}"
        assert api.get(url).json() == task
        done = (
            api.patch(url, json={"completed": True}).raise_for_status().json()
        )
        assert done["completed"] and done["completed_at"]
        params = {"completed": True, "category_id": category["id"]}
        assert api.get("/tasks", params=params).json() == [done]
        assert api.delete(url).status_code == 204
        assert api.get(url).status_code == 404
