"""Инициализация API, подключение к базе и Redis"""

from asyncio import to_thread
from contextlib import asynccontextmanager

from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.staticfiles import StaticFiles
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.api import auth, preferences, storage, tasks
from app.core.config import DATABASE, REDIS_URL
from app.db.session import create_db_engine


def apply_migrations(path: str):
    config = Config("alembic.ini")
    config.attributes["database"] = path
    command.upgrade(config, "head")


def create_app(path: str = DATABASE, cache: Redis | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        await to_thread(apply_migrations, path)
        engine = create_db_engine(path)
        app.state.sessions = async_sessionmaker(engine, expire_on_commit=False)
        app.state.redis = cache or Redis.from_url(
            REDIS_URL, decode_responses=True
        )
        try:
            await app.state.redis.ping()
            yield
        finally:
            await app.state.redis.aclose()
            await engine.dispose()

    api = FastAPI(title="To-Do App", lifespan=lifespan, docs_url=None)
    # Статику Swagger забираем локально, иначе при недоступном CDN
    # в /docs будет пустая страница.
    api.mount(
        "/docs/assets",
        StaticFiles(packages=[("swagger_ui", "static")]),
        name="swagger-assets",
    )

    @api.get("/docs", include_in_schema=False)
    async def docs():
        return get_swagger_ui_html(
            openapi_url=api.openapi_url,
            title=f"{api.title} - Swagger UI",
            swagger_js_url="/docs/assets/swagger-ui-bundle.js",
            swagger_css_url="/docs/assets/swagger-ui.css",
            swagger_favicon_url="/docs/assets/favicon-32x32.png",
        )

    api.include_router(auth.router)
    api.include_router(tasks.router)
    api.include_router(preferences.router)
    api.include_router(storage.router)
    return api


app = create_app()
