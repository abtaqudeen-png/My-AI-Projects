"""add notifications, ticket history, ticket times, cancelled assignments

Revision ID: c4d8e2f6a1b3
Revises: e8508c5a161f

Guarded throughout so a database created with the current models via
``init_db`` can also run ``alembic upgrade head`` without errors.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'c4d8e2f6a1b3'
down_revision: Union[str, Sequence[str], None] = 'e8508c5a161f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ASSIGNMENT_STATUSES = (
    'PENDING', 'ACCEPTED', 'REJECTED', 'WITHDRAWN', 'COMPLETED', 'CANCELLED',
)
OLD_ASSIGNMENT_STATUSES = (
    'PENDING', 'ACCEPTED', 'REJECTED', 'WITHDRAWN', 'COMPLETED',
)
NOTIFICATION_TYPES = (
    'TICKET_CREATED', 'TICKET_ASSIGNED', 'TICKET_WAITING', 'TICKET_ACCEPTED',
    'TICKET_REJECTED', 'TICKET_WITHDRAWN', 'ARRIVAL_SCHEDULED',
    'TICKET_STARTED', 'TICKET_COMPLETED', 'TICKET_CANCELLED',
    'TICKET_REASSIGNED',
)
EVENT_TYPES = (
    'CREATED', 'ASSIGNED', 'WAITING_ASSIGNMENT', 'ACCEPTED', 'REJECTED',
    'WITHDRAWN', 'ARRIVAL_SCHEDULED', 'STARTED', 'COMPLETED', 'CANCELLED',
    'REASSIGNED',
)
TICKET_STATUSES = (
    'NEW', 'ASSIGNED', 'ACCEPTED', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED',
)


def _inspector():
    return sa.inspect(op.get_bind())


def _columns(table: str) -> set:
    inspector = _inspector()
    if table not in inspector.get_table_names():
        return set()
    return {column['name'] for column in inspector.get_columns(table)}


def _set_assignment_status_enum(values) -> None:
    inspector = _inspector()
    if 'ticket_assignments' not in inspector.get_table_names():
        return
    checks = inspector.get_check_constraints('ticket_assignments')
    if any(
        all(f"'{value}'" in (check.get('sqltext') or '') for value in values)
        and len(values) == len(ASSIGNMENT_STATUSES)
        for check in checks
    ):
        return  # already includes CANCELLED (init_db-created database)
    with op.batch_alter_table(
        'ticket_assignments', recreate='always'
    ) as batch_op:
        batch_op.alter_column(
            'status',
            type_=sa.Enum(
                *values, name='assignmentstatus', native_enum=False
            ),
            existing_nullable=False,
        )


def upgrade() -> None:
    tables = set(_inspector().get_table_names())
    ticket_columns = _columns('tickets')

    if 'started_at' not in ticket_columns:
        op.add_column(
            'tickets',
            sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        )
    if 'completed_at' not in ticket_columns:
        op.add_column(
            'tickets',
            sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        )

    if 'notifications' not in tables:
        op.create_table(
            'notifications',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('user_id', sa.Integer(), nullable=False),
            sa.Column('ticket_id', sa.Integer(), nullable=True),
            sa.Column(
                'type',
                sa.Enum(*NOTIFICATION_TYPES, name='notificationtype',
                        native_enum=False),
                nullable=False,
            ),
            sa.Column('title', sa.String(length=200), nullable=False),
            sa.Column('message', sa.Text(), nullable=False),
            sa.Column('is_read', sa.Boolean(), nullable=False),
            sa.Column('read_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True),
                      server_default=sa.text('(CURRENT_TIMESTAMP)'),
                      nullable=False),
            sa.ForeignKeyConstraint(['ticket_id'], ['tickets.id']),
            sa.ForeignKeyConstraint(['user_id'], ['users.id']),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index(
            op.f('ix_notifications_id'), 'notifications', ['id'], unique=False
        )
        op.create_index(
            op.f('ix_notifications_user_id'), 'notifications', ['user_id'],
            unique=False,
        )
        op.create_index(
            op.f('ix_notifications_ticket_id'), 'notifications', ['ticket_id'],
            unique=False,
        )
        op.create_index(
            op.f('ix_notifications_is_read'), 'notifications', ['is_read'],
            unique=False,
        )

    if 'ticket_history' not in tables:
        op.create_table(
            'ticket_history',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('ticket_id', sa.Integer(), nullable=False),
            sa.Column('actor_id', sa.Integer(), nullable=True),
            sa.Column(
                'event_type',
                sa.Enum(*EVENT_TYPES, name='ticketeventtype',
                        native_enum=False),
                nullable=False,
            ),
            sa.Column(
                'from_status',
                sa.Enum(*TICKET_STATUSES, name='ticketstatus',
                        native_enum=False),
                nullable=True,
            ),
            sa.Column(
                'to_status',
                sa.Enum(*TICKET_STATUSES, name='ticketstatus',
                        native_enum=False),
                nullable=True,
            ),
            sa.Column('details', sa.Text(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True),
                      server_default=sa.text('(CURRENT_TIMESTAMP)'),
                      nullable=False),
            sa.ForeignKeyConstraint(['actor_id'], ['users.id']),
            sa.ForeignKeyConstraint(['ticket_id'], ['tickets.id']),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index(
            op.f('ix_ticket_history_id'), 'ticket_history', ['id'],
            unique=False,
        )
        op.create_index(
            op.f('ix_ticket_history_ticket_id'), 'ticket_history',
            ['ticket_id'], unique=False,
        )
        op.create_index(
            op.f('ix_ticket_history_actor_id'), 'ticket_history', ['actor_id'],
            unique=False,
        )

    _set_assignment_status_enum(ASSIGNMENT_STATUSES)

    index_names = {
        index['name']
        for index in _inspector().get_indexes('ticket_assignments')
    }
    if 'uq_ticket_assignments_one_active' not in index_names:
        op.create_index(
            'uq_ticket_assignments_one_active',
            'ticket_assignments',
            ['ticket_id'],
            unique=True,
            sqlite_where=sa.text("status IN ('PENDING', 'ACCEPTED')"),
            postgresql_where=sa.text("status IN ('PENDING', 'ACCEPTED')"),
        )


def downgrade() -> None:
    tables = set(_inspector().get_table_names())

    if 'ticket_assignments' in tables:
        index_names = {
            index['name']
            for index in _inspector().get_indexes('ticket_assignments')
        }
        if 'uq_ticket_assignments_one_active' in index_names:
            op.drop_index(
                'uq_ticket_assignments_one_active',
                table_name='ticket_assignments',
            )
        # Fails if CANCELLED assignment rows exist, by design: downgrading
        # would otherwise silently lose their meaning.
        _set_assignment_status_enum(OLD_ASSIGNMENT_STATUSES)

    if 'ticket_history' in tables:
        op.drop_table('ticket_history')
    if 'notifications' in tables:
        op.drop_table('notifications')

    ticket_columns = _columns('tickets')
    if 'completed_at' in ticket_columns:
        op.drop_column('tickets', 'completed_at')
    if 'started_at' in ticket_columns:
        op.drop_column('tickets', 'started_at')
