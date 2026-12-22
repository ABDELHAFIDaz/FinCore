"""add password hash to users

Revision ID: a1c4e7f90b12
Revises: 2e5817f8cc71
Create Date: 2026-12-22 12:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

from app.core.config import get_settings
from app.core.security import hash_password

revision: str = "a1c4e7f90b12"
down_revision: Union[str, Sequence[str], None] = "2e5817f8cc71"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    password = get_settings().admin_password
    if not password:
        raise RuntimeError("Set ADMIN_PASSWORD in .env before running this migration.")

    op.add_column("users", sa.Column("password_hash", sa.String(255), nullable=True))
    op.execute(
        sa.text("UPDATE users SET password_hash = :hash WHERE email = 'admin@finbank.com'")
        .bindparams(hash=hash_password(password))
    )


def downgrade() -> None:
    op.drop_column("users", "password_hash")
