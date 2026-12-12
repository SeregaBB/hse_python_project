"""Добавляем тему в настройки пользователя"""

import sqlalchemy as sa
from alembic import op

revision = "ab9202036cee"
down_revision = "c45d02df5453"


def upgrade():
    op.add_column(
        "users",
        sa.Column(
            "theme", sa.String(), nullable=False, server_default="light"
        ),
    )


def downgrade():
    op.drop_column("users", "theme")
