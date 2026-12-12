"""Регистрация, логин и проверка токенов после смены пароля"""

import pytest


def test_registration_and_login(client):
    data = {
        "login": "name",
        "password": "12345678",
        "first_name": "А",
        "last_name": "Б",
    }
    assert client.post("/auth/register", json=data).json() == {"id": 1}
    assert client.post("/auth/register", json=data).status_code == 409
    for login in ("name", "' OR 1=1 --"):
        assert (
            client.post(
                "/auth/login", json={"login": login, "password": "wrongpass"}
            ).status_code
            == 401
        )
    assert client.get("/tasks").status_code == 401
    assert (
        client.get(
            "/tasks", headers={"Authorization": "Bearer invalid"}
        ).status_code
        == 401
    )


@pytest.mark.parametrize(
    "field,value",
    [
        ("login", " "),
        ("first_name", ""),
        ("last_name", "a" * 81),
        ("password", "1234567"),
        ("password", " " * 8),
    ],
)
def test_bad_registration(client, field, value):
    data = {
        "login": "name",
        "password": "12345678",
        "first_name": "А",
        "last_name": "Б",
    }
    data[field] = value
    assert client.post("/auth/register", json=data).status_code == 422


def test_rotation_and_password(api):
    login = {"login": "user", "password": "password1"}
    tokens = api.post("/auth/login", json=login).json()
    refresh = {"refresh_token": tokens["refresh_token"]}
    new = api.post("/auth/refresh", json=refresh).json()
    assert new["access_token"] != tokens["access_token"]
    assert api.post("/auth/refresh", json=refresh).status_code == 401
    change = {"old_password": "incorrect", "new_password": "password2"}
    assert api.put("/auth/password", json=change).status_code == 401
    change["old_password"] = login["password"]
    assert api.put("/auth/password", json=change).status_code == 204
    assert api.get("/tasks").status_code == 401
    assert (
        api.post(
            "/auth/refresh", json={"refresh_token": new["refresh_token"]}
        ).status_code
        == 401
    )
    assert api.post("/auth/login", json=login).status_code == 401
    login["password"] = "password2"
    assert api.post("/auth/login", json=login).status_code == 200
