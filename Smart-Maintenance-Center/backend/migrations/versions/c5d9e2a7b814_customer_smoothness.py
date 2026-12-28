"""customer smoothness: profile/prefs, preferred visit, preventive
confirmation, human handoff

Revision ID: c5d9e2a7b814
Revises: b7d4e2f91a03
Create Date: 2026-12-28

- users gain phone + notify_ticket_updates/notify_comments/
  notify_preventive (default true; building/apartment stay admin-set).
- tickets gain preferred_visit_at/preferred_visit_note (informational
  only; never affects SLA/matching/safety).
- preventive_plans gain customer confirmation / reschedule-request
  fields for the current cycle.
- human_handoff_requests (طلب تحدث مع موظف escalation records).
- notifications/ticket_history enums gain preventive_visit/
  reschedule_request/human_handoff and reschedule_requested values.

Downgrade deletes rows using the new notification/history enum values
(they cannot exist under the old check constraints) and drops the new
columns/table.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "c5d9e2a7b814"
down_revision: Union[str, Sequence[str], None] = "b7d4e2f91a03"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

NOTIFICATION_TYPES = [
    "TICKET_CREATED", "TICKET_ASSIGNED", "TICKET_WAITING",
    "TICKET_ACCEPTED", "TICKET_REJECTED", "TICKET_WITHDRAWN",
    "ARRIVAL_SCHEDULED", "TICKET_STARTED", "TICKET_COMPLETED",
    "TICKET_CANCELLED", "TICKET_REASSIGNED", "EMERGENCY_ESCALATED",
    "SLA_ESCALATED", "CLASSIFICATION_UPDATED",
    "TICKET_COMMENT", "TICKET_ATTACHMENT", "TICKET_RATED",
    "TICKET_REOPENED",
    "PREVENTIVE_VISIT", "RESCHEDULE_REQUEST", "HUMAN_HANDOFF",
]
OLD_NOTIFICATION_TYPES = NOTIFICATION_TYPES[:-3]
HISTORY_TYPES = [
    "CREATED", "ASSIGNED", "WAITING_ASSIGNMENT", "ACCEPTED",
    "REJECTED", "WITHDRAWN", "ARRIVAL_SCHEDULED", "STARTED",
    "COMPLETED", "CANCELLED", "REASSIGNED",
    "CLASSIFICATION_UPDATED", "SLA_ESCALATED",
    "COMMENT_ADDED", "ATTACHMENT_ADDED", "ATTACHMENT_DELETED",
    "RATED", "REOPENED",
    "RESCHEDULE_REQUESTED",
]
OLD_HISTORY_TYPES = HISTORY_TYPES[:-1]


def _additions():
    return {
        "users": [
        ("phone", sa.Column("phone", sa.String(20), nullable=True)),
        ("notify_ticket_updates", sa.Column(
            "notify_ticket_updates", sa.Boolean(), nullable=False,
            server_default=sa.true())),
        ("notify_comments", sa.Column(
            "notify_comments", sa.Boolean(), nullable=False,
            server_default=sa.true())),
        ("notify_preventive", sa.Column(
            "notify_preventive", sa.Boolean(), nullable=False,
            server_default=sa.true())),
        ],
        "tickets": [
        ("preferred_visit_at", sa.Column(
            "preferred_visit_at", sa.DateTime(timezone=True),
            nullable=True)),
        ("preferred_visit_note", sa.Column(
            "preferred_visit_note", sa.String(500), nullable=True)),
        ],
        "preventive_plans": [
        ("customer_confirmed_at", sa.Column(
            "customer_confirmed_at", sa.DateTime(timezone=True),
            nullable=True)),
        ("customer_reschedule_at", sa.Column(
            "customer_reschedule_at", sa.DateTime(timezone=True),
            nullable=True)),
        ("customer_reschedule_note", sa.Column(
            "customer_reschedule_note", sa.Text(), nullable=True)),
        ("customer_reschedule_requested_at", sa.Column(
            "customer_reschedule_requested_at",
            sa.DateTime(timezone=True), nullable=True)),
        ],
    }


def _inspector():
    return sa.inspect(op.get_bind())


def _columns(table: str) -> set[str]:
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
    for table, additions in _additions().items():
        existing = _columns(table)
        for name, column in additions:
            if existing and name not in existing:
                op.add_column(table, column)

    if "human_handoff_requests" not in _inspector().get_table_names():
        op.create_table(
            "human_handoff_requests",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("customer_id", sa.Integer(), nullable=False),
            sa.Column("ticket_id", sa.Integer(), nullable=True),
            sa.Column("message", sa.Text(), nullable=True),
            sa.Column(
                "status", sa.String(20), nullable=False,
                server_default="open",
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
            "ix_human_handoff_requests_id", "human_handoff_requests", ["id"]
        )
        op.create_index(
            "ix_human_handoff_requests_customer_id",
            "human_handoff_requests", ["customer_id"],
        )
        op.create_index(
            "ix_human_handoff_requests_ticket_id",
            "human_handoff_requests", ["ticket_id"],
        )
        op.create_index(
            "ix_human_handoff_requests_created_at",
            "human_handoff_requests", ["created_at"],
        )

    _set_enum("notifications", "type", NOTIFICATION_TYPES, "notificationtype")
    _set_enum("ticket_history", "event_type", HISTORY_TYPES, "ticketeventtype")


def downgrade() -> None:
    bind = op.get_bind()
    tables = set(_inspector().get_table_names())
    if "notifications" in tables:
        bind.execute(sa.text(
            "DELETE FROM notifications WHERE type IN "
            "('PREVENTIVE_VISIT', 'RESCHEDULE_REQUEST', 'HUMAN_HANDOFF')"
        ))
    if "ticket_history" in tables:
        bind.execute(sa.text(
            "DELETE FROM ticket_history "
            "WHERE event_type = 'RESCHEDULE_REQUESTED'"
        ))
    _set_enum(
        "ticket_history", "event_type", OLD_HISTORY_TYPES, "ticketeventtype"
    )
    _set_enum(
        "notifications", "type", OLD_NOTIFICATION_TYPES, "notificationtype"
    )
    if "human_handoff_requests" in _inspector().get_table_names():
        op.drop_table("human_handoff_requests")
    for table, additions in _additions().items():
        existing = _columns(table)
        for name, _column in reversed(additions):
            if name in existing:
                op.drop_column(table, name)
