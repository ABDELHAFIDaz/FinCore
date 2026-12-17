"""seed admin user

Revision ID: 8bd3c99eb106
Revises: fd7df83fa159
Create Date: 2026-12-17 14:38:32.481363

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '8bd3c99eb106'
down_revision: Union[str, Sequence[str], None] = 'fd7df83fa159'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        """
        INSERT INTO users (first_name, last_name, email, status, role_id)
        SELECT 'System', 'Admin', 'admin@finbank.com', 'ACTIVE', id
        FROM roles WHERE name = 'ADMIN'
        """
    )


def downgrade() -> None:
    op.execute("DELETE FROM users WHERE email = 'admin@finbank.com'")
