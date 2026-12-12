"""Настройки темы и выгрузка задач. Запрос в WebDAV мокаем."""

import httpx

from app.core import config


def test_user_theme(api, signup):
    assert api.get("/me/theme").json() == {"theme": "light"}
    assert api.put("/me/theme", json={"theme": "blue"}).status_code == 422
    assert api.put("/me/theme", json={"theme": "dark"}).status_code == 200
    assert api.get("/me/theme").json() == {"theme": "dark"}
    api.headers.update(signup("other"))
    assert api.get("/me/theme").json() == {"theme": "light"}


def test_export_tasks_to_webdav(api, monkeypatch, signup):
    monkeypatch.setattr(config, "WEBDAV_URL", "")
    assert api.put("/storage/tasks").status_code == 503
    api.post("/tasks", json={"title": "Private"})
    api.headers.update(signup("other"))
    api.post("/categories", json={"name": "Test"})
    api.post("/tasks", json={"title": "Export", "category_id": 1})
    monkeypatch.setattr(config, "WEBDAV_URL", "https://example.org/dav/")

    async def put(self, url, json):
        assert url == "https://example.org/dav/tasks-2.json"
        assert [t["title"] for t in json["tasks"]] == ["Export"]
        assert json["categories"] == [{"name": "Test", "id": 1}]
        return httpx.Response(status, request=httpx.Request("PUT", url))

    monkeypatch.setattr(httpx.AsyncClient, "put", put)
    status = 201
    assert api.put("/storage/tasks").status_code == 204
    status = 403
    assert api.put("/storage/tasks").status_code == 502
