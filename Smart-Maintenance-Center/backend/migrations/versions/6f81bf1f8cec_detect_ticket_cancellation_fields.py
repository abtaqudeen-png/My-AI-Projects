"""detect ticket cancellation fields

Revision ID: 6f81bf1f8cec
Revises: 1a3fc0adb026
Create Date: 2026-12-19 21:03:23.749728

Guarded so databases created via ``init_db`` (which already have these
columns) can still run ``alembic upgrade head``.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '6f81bf1f8cec'
down_revision: Union[str, Sequence[str], None] = '1a3fc0adb026'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _columns(table: str) -> set:
    inspector = sa.inspect(op.get_bind())
    if table not in inspector.get_table_names():
        return set()
    return {column['name'] for column in inspector.get_columns(table)}


def upgrade() -> None:
    columns = _columns('tickets')
    if 'cancellation_reason' not in columns:
        op.add_column(
            'tickets', sa.Column('cancellation_reason', sa.Text(), nullable=True)
        )
    if 'cancelled_at' not in columns:
        op.add_column(
            'tickets',
            sa.Column('cancelled_at', sa.DateTime(timezone=True), nullable=True),
        )


def downgrade() -> None:
    columns = _columns('tickets')
    if 'cancelled_at' in columns:
        op.drop_column('tickets', 'cancelled_at')
    if 'cancellation_reason' in columns:
        op.drop_column('tickets', 'cancellation_reason')
