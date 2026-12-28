"""admin control: SLA fields, safety floor, audit log

Revision ID: d5f2a8c41e07
Revises: b3e7a1c9d204
Create Date: 2026-12-28

Phase 1 (admin daily control):
- tickets gain severity_floor (safety-rules floor an admin edit may
  not go below), classification_source, SLA response/resolution
  deadlines, responded_at and persisted escalation level.
- audit_logs table (who changed what and when; no secrets).
- notifications/ticket_history enums gain SLA/classification values.

Existing tickets: critical ones keep a CRITICAL floor; others get a
LOW floor so an admin can correct a legacy classification with a
reason. SLA deadlines are backfilled from created_at using the
documented default windows.
"""

from datetime import timedelta
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "d5f2a8c41e07"
down_revision: Union[str, Sequence[str], None] = "b3e7a1c9d204"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SEVERITIES = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
NOTIFICATION_TYPES = [
    "TICKET_CREATED", "TICKET_ASSIGNED", "TICKET_WAITING",
    "TICKET_ACCEPTED", "TICKET_REJECTED", "TICKET_WITHDRAWN",
    "ARRIVAL_SCHEDULED", "TICKET_STARTED", "TICKET_COMPLETED",
    "TICKET_CANCELLED", "TICKET_REASSIGNED", "EMERGENCY_ESCALATED",
    "SLA_ESCALATED", "CLASSIFICATION_UPDATED",
]
OLD_NOTIFICATION_TYPES = NOTIFICATION_TYPES[:-2]
HISTORY_TYPES = [
    "CREATED", "ASSIGNED", "WAITING_ASSIGNMENT", "ACCEPTED",
    "REJECTED", "WITHDRAWN", "ARRIVAL_SCHEDULED", "STARTED",
    "COMPLETED", "CANCELLED", "REASSIGNED",
    "CLASSIFICATION_UPDATED", "SLA_ESCALATED",
]
OLD_HISTORY_TYPES = HISTORY_TYPES[:-2]

# priority name -> (response minutes, resolution minutes) defaults
SLA_DEFAULTS = {
    "URGENT": (15, 240),
    "HIGH": (60, 1440),
    "NORMAL": (240, 4320),
    "LOW": (1440, 10080),
}


def _inspector():
    return sa.inspect(op.get_bind())


def _columns(table):
    if table not in _inspector().get_table_names():
        return set()
    return {c["name"] for c in _inspector().get_columns(table)}


def _set_enum(table, column, values, enum_name):
    checks = _inspector().get_check_constraints(table)
    if any(
        all(f"'{v}'" in (c.get("sqltext") or "") for v in values)
        for c in checks
    ):
        return
    with op.batch_alter_table(table, recreate="always") as batch:
        batch.alter_column(
            column,
            existing_type=sa.String(),
            type_=sa.Enum(*values, name=enum_name, native_enum=False),
            existing_nullable=False,
        )


def upgrade() -> None:
    ticket_columns = _columns("tickets")
    additions = [
        ("severity_floor", sa.Column(
            "severity_floor",
            sa.Enum(*SEVERITIES, name="ticketseverity", native_enum=False),
            nullable=False, server_default="LOW",
        )),
        ("classification_source", sa.Column(
            "classification_source", sa.String(30), nullable=False,
            server_default="system_rules",
        )),
        ("response_due_at", sa.Column(
            "response_due_at", sa.DateTime(timezone=True), nullable=True)),
        ("resolution_due_at", sa.Column(
            "resolution_due_at", sa.DateTime(timezone=True), nullable=True)),
        ("responded_at", sa.Column(
            "responded_at", sa.DateTime(timezone=True), nullable=True)),
        ("sla_escalation_level", sa.Column(
            "sla_escalation_level", sa.Integer(), nullable=False,
            server_default="0",
        )),
        ("sla_escalated_at", sa.Column(
            "sla_escalated_at", sa.DateTime(timezone=True), nullable=True)),
    ]
    for name, column in additions:
        if name not in ticket_columns:
            op.add_column("tickets", column)

    bind = op.get_bind()
    # Critical legacy tickets keep their safety floor.
    bind.execute(sa.text(
        "UPDATE tickets SET severity_floor = 'CRITICAL' "
        "WHERE severity = 'CRITICAL'"
    ))
    # Backfill SLA deadlines from created_at with default windows.
    rows = bind.execute(sa.text(
        "SELECT id, priority, created_at FROM tickets "
        "WHERE response_due_at IS NULL OR resolution_due_at IS NULL"
    )).fetchall()
    for ticket_id, priority, created_at in rows:
        if created_at is None:
            continue
        if isinstance(created_at, str):
            from datetime import datetime

            try:
                created_at = datetime.fromisoformat(created_at)
            except ValueError:
                continue
        response, resolution = SLA_DEFAULTS.get(
            str(priority).upper(), SLA_DEFAULTS["NORMAL"]
        )
        bind.execute(
            sa.text(
                "UPDATE tickets SET response_due_at = :r, "
                "resolution_due_at = :s WHERE id = :id"
            ),
            {
                "r": created_at + timedelta(minutes=response),
                "s": created_at + timedelta(minutes=resolution),
                "id": ticket_id,
            },
        )

    if "audit_logs" not in _inspector().get_table_names():
        op.create_table(
            "audit_logs",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("actor_id", sa.Integer(), nullable=True),
            sa.Column("action", sa.String(80), nullable=False),
            sa.Column("entity_type", sa.String(40), nullable=False),
            sa.Column("entity_id", sa.Integer(), nullable=True),
            sa.Column("before", sa.Text(), nullable=True),
            sa.Column("after", sa.Text(), nullable=True),
            sa.Column("reason", sa.Text(), nullable=True),
            sa.Column(
                "created_at", sa.DateTime(timezone=True),
                server_default=sa.func.now(), nullable=False,
            ),
            sa.ForeignKeyConstraint(["actor_id"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
        for column in ("actor_id", "action", "entity_type",
                       "entity_id", "created_at"):
            op.create_index(
                f"ix_audit_logs_{column}", "audit_logs", [column]
            )

    _set_enum("notifications", "type", NOTIFICATION_TYPES, "notificationtype")
    _set_enum("ticket_history", "event_type", HISTORY_TYPES, "ticketeventtype")


def downgrade() -> None:
    _set_enum(
        "ticket_history", "event_type", OLD_HISTORY_TYPES, "ticketeventtype"
    )
    _set_enum(
        "notifications", "type", OLD_NOTIFICATION_TYPES, "notificationtype"
    )
    if "audit_logs" in _inspector().get_table_names():
        op.drop_table("audit_logs")
    ticket_columns = _columns("tickets")
    for name in (
        "sla_escalated_at", "sla_escalation_level", "responded_at",
        "resolution_due_at", "response_due_at", "classification_source",
        "severity_floor",
    ):
        if name in ticket_columns:
            op.drop_column("tickets", name)
