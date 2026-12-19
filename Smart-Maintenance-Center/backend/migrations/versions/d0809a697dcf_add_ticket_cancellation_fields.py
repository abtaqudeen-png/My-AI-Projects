"""add ticket cancellation fields

Revision ID: d0809a697dcf
Revises: 9ad7f96f2213
Create Date: 2026-12-19 20:55:45.645050

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd0809a697dcf'
down_revision: Union[str, Sequence[str], None] = '9ad7f96f2213'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
