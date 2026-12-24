"""customer residence, ticket extraction fields, emergency events

Revision ID: b3e7a1c9d204
Revises: a7c1e9f4b2d6
Create Date: 2026-12-24

Building/apartment move onto the customer account (entered by the
admin at account creation, nullable so existing rows migrate safely).
Tickets gain the explicitly-extracted fault location / start time.
Emergency events record critical safety escalations independently of
any confirmed ordinary ticket.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b3e7a1c9d204"
down_revision: Union[str, Sequence[str], None] = "a7c1e9f4b2d6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "users", sa.Column("building_number", sa.String(length=50), nullable=True)
    )
    op.add_column(
        "users", sa.Column("apartment_number", sa.String(length=50), nullable=True)
    )
    op.add_column(
        "tickets", sa.Column("fault_location", sa.String(length=100), nullable=True)
    )
    op.add_column(
        "tickets", sa.Column("started_since", sa.String(length=100), nullable=True)
    )
    op.create_table(
        "emergency_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("customer_id", sa.Integer(), nullable=False),
        sa.Column("ticket_id", sa.Integer(), nullable=True),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("maintenance_type", sa.String(length=50), nullable=False),
        sa.Column("safety_category", sa.String(length=50), nullable=True),
        sa.Column("building_number", sa.String(length=50), nullable=True),
        sa.Column("apartment_number", sa.String(length=50), nullable=True),
        sa.Column("fault_location", sa.String(length=100), nullable=True),
        sa.Column(
            "status",
            sa.Enum(
                "escalated", "linked_to_ticket", "resolved",
                name="emergencystatus", native_enum=False,
            ),
            nullable=False,
        ),
        sa.Column(
            "created_at", sa.DateTime(timezone=True),
            server_default=sa.func.now(), nullable=False,
        ),
        sa.ForeignKeyConstraint(["customer_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["ticket_id"], ["tickets.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_emergency_events_customer_id", "emergency_events", ["customer_id"]
    )
    op.create_index(
        "ix_emergency_events_ticket_id", "emergency_events", ["ticket_id"]
    )


def downgrade() -> None:
    op.drop_index("ix_emergency_events_ticket_id", table_name="emergency_events")
    op.drop_index("ix_emergency_events_customer_id", table_name="emergency_events")
    op.drop_table("emergency_events")
    op.drop_column("tickets", "started_since")
    op.drop_column("tickets", "fault_location")
    op.drop_column("users", "apartment_number")
    op.drop_column("users", "building_number")
