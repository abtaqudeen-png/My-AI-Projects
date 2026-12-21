"""add reserved AI chat tables (ai_conversations, ai_messages)

Revision ID: a7c1e9f4b2d6
Revises: c4d8e2f6a1b3

Storage for the future customer <-> AI assistant chat. No AI provider
is enabled yet; the tables are reserved so the AI phase plugs in
without a schema redesign. Guarded so a database created with the
current models via ``init_db`` can also run ``alembic upgrade head``.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'a7c1e9f4b2d6'
down_revision: Union[str, Sequence[str], None] = 'c4d8e2f6a1b3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

AI_MESSAGE_SENDERS = ('CUSTOMER', 'ASSISTANT', 'SYSTEM')


def _tables() -> set:
    return set(sa.inspect(op.get_bind()).get_table_names())


def upgrade() -> None:
    tables = _tables()

    if 'ai_conversations' not in tables:
        op.create_table(
            'ai_conversations',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('customer_id', sa.Integer(), nullable=False),
            sa.Column('ticket_id', sa.Integer(), nullable=True),
            sa.Column('title', sa.String(length=200), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True),
                      server_default=sa.text('(CURRENT_TIMESTAMP)'),
                      nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True),
                      server_default=sa.text('(CURRENT_TIMESTAMP)'),
                      nullable=False),
            sa.ForeignKeyConstraint(['customer_id'], ['users.id']),
            sa.ForeignKeyConstraint(['ticket_id'], ['tickets.id']),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index(
            op.f('ix_ai_conversations_id'), 'ai_conversations', ['id'],
            unique=False,
        )
        op.create_index(
            op.f('ix_ai_conversations_customer_id'), 'ai_conversations',
            ['customer_id'], unique=False,
        )
        op.create_index(
            op.f('ix_ai_conversations_ticket_id'), 'ai_conversations',
            ['ticket_id'], unique=False,
        )

    if 'ai_messages' not in tables:
        op.create_table(
            'ai_messages',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('conversation_id', sa.Integer(), nullable=False),
            sa.Column(
                'sender',
                sa.Enum(*AI_MESSAGE_SENDERS, name='aimessagesender',
                        native_enum=False),
                nullable=False,
            ),
            sa.Column('content', sa.Text(), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True),
                      server_default=sa.text('(CURRENT_TIMESTAMP)'),
                      nullable=False),
            sa.ForeignKeyConstraint(
                ['conversation_id'], ['ai_conversations.id'],
                ondelete='CASCADE',
            ),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index(
            op.f('ix_ai_messages_id'), 'ai_messages', ['id'], unique=False
        )
        op.create_index(
            op.f('ix_ai_messages_conversation_id'), 'ai_messages',
            ['conversation_id'], unique=False,
        )


def downgrade() -> None:
    tables = _tables()
    if 'ai_messages' in tables:
        op.drop_table('ai_messages')
    if 'ai_conversations' in tables:
        op.drop_table('ai_conversations')
