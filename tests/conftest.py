"""Для каждого теста поднимаем отдельную базу и накатываем миграции."""

import pytest
from fakeredis.aioredis import FakeRedis
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client(tmp_path):
    app = create_app(
        str(tmp_path / "test.db"), FakeRedis(decode_responses=True)
    )
    with TestClient(app) as client:
        yield client


@pytest.fixture
def signup(client):
    def register(login="user"):
        credentials = {"login": login, "password": "password1"}
        response = client.post(
            "/auth/register",
            json={**credentials, "first_name": "Анна", "last_name": "Иванова"},
        )
        assert response.status_code == 201
        tokens = client.post("/auth/login", json=credentials).json()
        return {"Authorization": "Bearer " + tokens["access_token"]}

    return register


@pytest.fixture
def api(client, signup):
    client.headers.update(signup())
    return client
