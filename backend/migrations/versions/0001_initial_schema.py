"""Create the initial Companion OS schema.

Revision ID: 0001_initial_schema
Revises:
"""
from alembic import op
from app.db import Base
from app import models  # noqa: F401 - register all ORM metadata

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Metadata create_all is idempotent and also adopts existing local databases.
    Base.metadata.create_all(bind=op.get_bind())


def downgrade() -> None:
    Base.metadata.drop_all(bind=op.get_bind())
