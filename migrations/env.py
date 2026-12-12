"""Миграции для локальной базы SQLite"""

from alembic import context
from sqlalchemy import URL, create_engine

from app.core.config import DATABASE
from app.models.entities import Base

path = context.config.attributes.get("database", DATABASE)
url = URL.create("sqlite", database=path)

if context.is_offline_mode():
    context.configure(
        url=url, target_metadata=Base.metadata, literal_binds=True
    )
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = create_engine(url)
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=Base.metadata,
            render_as_batch=True,
        )
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()
