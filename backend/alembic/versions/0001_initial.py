"""initial baseline schema

Baseline migration: creates the full schema from the current SQLAlchemy models.
Subsequent schema changes should use ``alembic revision --autogenerate``.

Revision ID: 0001_initial
Revises:
Create Date: 2026-07-01
"""
from typing import Sequence, Union

from alembic import op

from app.database import Base
import app.models  # noqa: F401  (registers all models on Base.metadata)

revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
