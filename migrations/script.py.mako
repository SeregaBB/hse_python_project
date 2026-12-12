"""${message}

Номер миграции: ${up_revision}
Предыдущая миграция: ${down_revision | comma,n}
Дата создания: ${create_date}

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
${imports if imports else ""}

# По этим id Alembic определяет порядок миграций.
revision: str = ${repr(up_revision)}
down_revision: Union[str, Sequence[str], None] = ${repr(down_revision)}
branch_labels: Union[str, Sequence[str], None] = ${repr(branch_labels)}
depends_on: Union[str, Sequence[str], None] = ${repr(depends_on)}


def upgrade() -> None:
    """Применяем миграцию."""
    ${upgrades if upgrades else "pass"}


def downgrade() -> None:
    """Откатываем миграцию."""
    ${downgrades if downgrades else "pass"}
