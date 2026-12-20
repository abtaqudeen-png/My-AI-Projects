"""initial schema

Revision ID: 9ad7f96f2213
Revises:
Create Date: 2026-12-19 20:52:05.264322

Originally generated empty (the tables had been created by ``init_db``), so
``alembic upgrade head`` failed on a fresh database. It now creates the
``users`` and ``tickets`` tables, guarded so databases that already have
them (created via ``init_db``) upgrade without error.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '9ad7f96f2213'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _table_names() -> set:
    return set(sa.inspect(op.get_bind()).get_table_names())


def upgrade() -> None:
    tables = _table_names()

    if 'users' not in tables:
        op.create_table(
            'users',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('username', sa.String(length=50), nullable=False),
            sa.Column('full_name', sa.String(length=150), nullable=False),
            sa.Column('hashed_password', sa.String(length=255), nullable=False),
            sa.Column(
                'role',
                sa.Enum('ADMIN', 'TECHNICIAN', 'CUSTOMER',
                        name='userrole', native_enum=False),
                nullable=False,
            ),
            sa.Column('is_active', sa.Boolean(), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True),
                      server_default=sa.text('(CURRENT_TIMESTAMP)'),
                      nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True),
                      server_default=sa.text('(CURRENT_TIMESTAMP)'),
                      nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index(op.f('ix_users_id'), 'users', ['id'], unique=False)
        op.create_index(
            op.f('ix_users_username'), 'users', ['username'], unique=True
        )

    if 'tickets' not in tables:
        op.create_table(
            'tickets',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('title', sa.String(length=150), nullable=False),
            sa.Column('description', sa.Text(), nullable=False),
            sa.Column('maintenance_type', sa.String(length=50), nullable=False),
            sa.Column('building_number', sa.String(length=50), nullable=False),
            sa.Column('apartment_number', sa.String(length=50), nullable=False),
            sa.Column(
                'severity',
                sa.Enum('LOW', 'MEDIUM', 'HIGH', 'CRITICAL',
                        name='ticketseverity', native_enum=False),
                nullable=False,
            ),
            sa.Column(
                'priority',
                sa.Enum('LOW', 'NORMAL', 'HIGH', 'URGENT',
                        name='ticketpriority', native_enum=False),
                nullable=False,
            ),
            sa.Column(
                'status',
                sa.Enum('NEW', 'ASSIGNED', 'ACCEPTED', 'IN_PROGRESS',
                        'COMPLETED', 'CANCELLED',
                        name='ticketstatus', native_enum=False),
                nullable=False,
            ),
            sa.Column('customer_id', sa.Integer(), nullable=False),
            sa.Column('technician_id', sa.Integer(), nullable=True),
            sa.Column('arrival_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True),
                      server_default=sa.text('(CURRENT_TIMESTAMP)'),
                      nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True),
                      server_default=sa.text('(CURRENT_TIMESTAMP)'),
                      nullable=False),
            sa.ForeignKeyConstraint(['customer_id'], ['users.id']),
            sa.ForeignKeyConstraint(['technician_id'], ['users.id']),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index(op.f('ix_tickets_id'), 'tickets', ['id'], unique=False)
        op.create_index(
            op.f('ix_tickets_customer_id'), 'tickets', ['customer_id'],
            unique=False,
        )
        op.create_index(
            op.f('ix_tickets_technician_id'), 'tickets', ['technician_id'],
            unique=False,
        )


def downgrade() -> None:
    tables = _table_names()
    if 'tickets' in tables:
        op.drop_table('tickets')
    if 'users' in tables:
        op.drop_table('users')
