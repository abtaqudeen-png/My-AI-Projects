"""add ticket cancellation fields

Revision ID: 1a3fc0adb026
Revises: d0809a697dcf
Create Date: 2026-12-19 20:59:32.077205

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '1a3fc0adb026'
down_revision: Union[str, Sequence[str], None] = 'd0809a697dcf'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
