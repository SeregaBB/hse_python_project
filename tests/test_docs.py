"""Проверяем, что Swagger подтягивает статику локально."""

import re


def test_local_swagger_assets(client):
    page = client.get("/docs")
    assert page.status_code == 200
    assets = re.findall(r'(?:src|href)="([^"]+)"', page.text)
    assert set(assets) == {
        "/docs/assets/swagger-ui-bundle.js",
        "/docs/assets/swagger-ui.css",
        "/docs/assets/favicon-32x32.png",
    }
    for path in assets:
        response = client.get(path)
        assert response.status_code == 200
        assert response.content
    assert "/tasks" in client.get("/openapi.json").json()["paths"]
