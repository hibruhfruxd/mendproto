"""baseline local-first schema

Revision ID: 0001_baseline
Revises: 
Create Date: 2026-11-24
"""
from alembic import op
import sqlalchemy as sa

revision = '0001_baseline'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Baseline migration for fresh DBs. Existing dev DBs use create_all + additive ensure.
    from app.database import Base
    from app import models  # noqa
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    # Non-destructive downgrade not provided for baseline safety.
    pass
