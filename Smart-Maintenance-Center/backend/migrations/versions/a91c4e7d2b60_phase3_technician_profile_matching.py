"""phase 3: technician profile, matching, waiting reason

Revision ID: a91c4e7d2b60
Revises: f2a7c9d31b04
Create Date: 2026-12-28

Phase 3 (technician operations):
- users gain technician profile columns: specialties/zones/work_days
  (JSON-encoded lists in Text; empty/null = generalist / all
  buildings / no schedule restriction, so legacy rows keep working),
  work_start/work_end local "HH:MM", availability enum
  (available/busy/on_leave, default available), max_open_tickets cap.
- tickets gain waiting_reason (Arabic, admin-facing; why a NEW ticket
  is still waiting under the matching ladder; cleared on assignment).

Buildings board and performance reports are derived views over
existing data and need no schema.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "a91c4e7d2b60"
down_revision: Union[str, Sequence[str], None] = "f2a7c9d31b04"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

AVAILABILITY = sa.Enum(
    "AVAILABLE", "BUSY", "ON_LEAVE",
    name="technicianavailability", native_enum=False,
)


def _columns(table: str) -> set[str]:
    inspector = sa.inspect(op.get_bind())
    if table not in inspector.get_table_names():
        return set()
    return {column["name"] for column in inspector.get_columns(table)}


def upgrade() -> None:
    user_columns = _columns("users")
    additions = [
        ("specialties", sa.Column("specialties", sa.Text(), nullable=True)),
        ("zones", sa.Column("zones", sa.Text(), nullable=True)),
        ("work_days", sa.Column("work_days", sa.Text(), nullable=True)),
        ("work_start", sa.Column("work_start", sa.String(5), nullable=True)),
        ("work_end", sa.Column("work_end", sa.String(5), nullable=True)),
        (
            "availability",
            sa.Column(
                "availability", AVAILABILITY,
                nullable=False, server_default="AVAILABLE",
            ),
        ),
        (
            "max_open_tickets",
            sa.Column("max_open_tickets", sa.Integer(), nullable=True),
        ),
    ]
    for name, column in additions:
        if name not in user_columns:
            op.add_column("users", column)

    if "waiting_reason" not in _columns("tickets"):
        op.add_column(
            "tickets", sa.Column("waiting_reason", sa.Text(), nullable=True)
        )


def downgrade() -> None:
    if "waiting_reason" in _columns("tickets"):
        op.drop_column("tickets", "waiting_reason")
    user_columns = _columns("users")
    for name in (
        "max_open_tickets", "availability", "work_end", "work_start",
        "work_days", "zones", "specialties",
    ):
        if name in user_columns:
            op.drop_column("users", name)
