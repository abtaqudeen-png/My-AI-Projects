"""phase 2: comments, attachments, rating, reopen

Revision ID: f2a7c9d31b04
Revises: d5f2a8c41e07
Create Date: 2026-12-28

Phase 2 (in-ticket interaction):
- ticket_comments (shared thread + admin/technician internal notes;
  append-only, no edit/delete).
- ticket_attachments (before/after/other; bytes in a database blob
  by default, storage_backend/storage_key reserved for a future
  external object-storage backend selected by environment only).
- ticket_ratings (1-5 stars, one row per completion; pre-reopen
  ratings preserved and flagged).
- tickets gain reopen_count/reopened_at/last_reopen_reason and
  completion_count (backfilled to 1 for already-completed tickets).
- ticket_history gains is_internal so internal-note entries can be
  hidden from the customer history view entirely.
- notifications/ticket_history enums gain comment/attachment/
  rating/reopen values.

Downgrade note: rows using the new notification/history enum values
must be deleted before downgrading, or the recreated check
constraint will reject them (same caveat as the phase 1 migration).
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "f2a7c9d31b04"
down_revision: Union[str, Sequence[str], None] = "d5f2a8c41e07"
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
]
OLD_NOTIFICATION_TYPES = NOTIFICATION_TYPES[:-4]
HISTORY_TYPES = [
    "CREATED", "ASSIGNED", "WAITING_ASSIGNMENT", "ACCEPTED",
    "REJECTED", "WITHDRAWN", "ARRIVAL_SCHEDULED", "STARTED",
    "COMPLETED", "CANCELLED", "REASSIGNED",
    "CLASSIFICATION_UPDATED", "SLA_ESCALATED",
    "COMMENT_ADDED", "ATTACHMENT_ADDED", "ATTACHMENT_DELETED",
    "RATED", "REOPENED",
]
OLD_HISTORY_TYPES = HISTORY_TYPES[:-5]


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
    tables = set(_inspector().get_table_names())

    ticket_columns = _columns("tickets")
    additions = [
        ("reopen_count", sa.Column(
            "reopen_count", sa.Integer(), nullable=False,
            server_default="0",
        )),
        ("reopened_at", sa.Column(
            "reopened_at", sa.DateTime(timezone=True), nullable=True)),
        ("last_reopen_reason", sa.Column(
            "last_reopen_reason", sa.Text(), nullable=True)),
        ("completion_count", sa.Column(
            "completion_count", sa.Integer(), nullable=False,
            server_default="0",
        )),
    ]
    for name, column in additions:
        if name not in ticket_columns:
            op.add_column("tickets", column)
    # Legacy completed tickets have had exactly one completion that
    # we know of, so their first rating attaches to completion 1.
    op.get_bind().execute(sa.text(
        "UPDATE tickets SET completion_count = 1 "
        "WHERE status = 'COMPLETED' AND completion_count = 0"
    ))

    history_columns = _columns("ticket_history")
    if "is_internal" not in history_columns:
        op.add_column(
            "ticket_history",
            sa.Column(
                "is_internal", sa.Boolean(), nullable=False,
                server_default=sa.false(),
            ),
        )

    if "ticket_comments" not in tables:
        op.create_table(
            "ticket_comments",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("ticket_id", sa.Integer(), nullable=False),
            sa.Column("author_id", sa.Integer(), nullable=False),
            sa.Column(
                "visibility",
                sa.Enum(
                    "SHARED", "INTERNAL",
                    name="commentvisibility", native_enum=False,
                ),
                nullable=False, server_default="SHARED",
            ),
            sa.Column("body", sa.Text(), nullable=False),
            sa.Column(
                "created_at", sa.DateTime(timezone=True),
                server_default=sa.func.now(), nullable=False,
            ),
            sa.ForeignKeyConstraint(["ticket_id"], ["tickets.id"]),
            sa.ForeignKeyConstraint(["author_id"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(
            "ix_ticket_comments_id", "ticket_comments", ["id"]
        )
        op.create_index(
            "ix_ticket_comments_ticket_id",
            "ticket_comments", ["ticket_id"],
        )
        op.create_index(
            "ix_ticket_comments_author_id",
            "ticket_comments", ["author_id"],
        )

    if "ticket_attachments" not in tables:
        op.create_table(
            "ticket_attachments",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("ticket_id", sa.Integer(), nullable=False),
            sa.Column("uploader_id", sa.Integer(), nullable=False),
            sa.Column(
                "category",
                sa.Enum(
                    "BEFORE", "AFTER", "OTHER",
                    name="attachmentcategory", native_enum=False,
                ),
                nullable=False, server_default="OTHER",
            ),
            sa.Column(
                "original_filename", sa.String(200), nullable=False
            ),
            sa.Column(
                "stored_filename", sa.String(120), nullable=False
            ),
            sa.Column("content_type", sa.String(100), nullable=False),
            sa.Column("size_bytes", sa.Integer(), nullable=False),
            sa.Column(
                "storage_backend", sa.String(30), nullable=False,
                server_default="database",
            ),
            sa.Column("storage_key", sa.String(500), nullable=True),
            sa.Column("data", sa.LargeBinary(), nullable=True),
            sa.Column(
                "created_at", sa.DateTime(timezone=True),
                server_default=sa.func.now(), nullable=False,
            ),
            sa.ForeignKeyConstraint(["ticket_id"], ["tickets.id"]),
            sa.ForeignKeyConstraint(["uploader_id"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(
            "ix_ticket_attachments_id", "ticket_attachments", ["id"]
        )
        op.create_index(
            "ix_ticket_attachments_ticket_id",
            "ticket_attachments", ["ticket_id"],
        )
        op.create_index(
            "ix_ticket_attachments_uploader_id",
            "ticket_attachments", ["uploader_id"],
        )

    if "ticket_ratings" not in tables:
        op.create_table(
            "ticket_ratings",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("ticket_id", sa.Integer(), nullable=False),
            sa.Column("customer_id", sa.Integer(), nullable=False),
            sa.Column("technician_id", sa.Integer(), nullable=True),
            sa.Column(
                "completion_number", sa.Integer(), nullable=False,
                server_default="1",
            ),
            sa.Column("stars", sa.Integer(), nullable=False),
            sa.Column("comment", sa.Text(), nullable=True),
            sa.Column(
                "is_pre_reopen", sa.Boolean(), nullable=False,
                server_default=sa.false(),
            ),
            sa.Column(
                "created_at", sa.DateTime(timezone=True),
                server_default=sa.func.now(), nullable=False,
            ),
            sa.Column(
                "updated_at", sa.DateTime(timezone=True),
                server_default=sa.func.now(), nullable=False,
            ),
            sa.CheckConstraint(
                "stars >= 1 AND stars <= 5",
                name="ck_ticket_ratings_stars",
            ),
            sa.ForeignKeyConstraint(["ticket_id"], ["tickets.id"]),
            sa.ForeignKeyConstraint(["customer_id"], ["users.id"]),
            sa.ForeignKeyConstraint(["technician_id"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint(
                "ticket_id", "completion_number",
                name="uq_ticket_ratings_ticket_completion",
            ),
        )
        op.create_index(
            "ix_ticket_ratings_id", "ticket_ratings", ["id"]
        )
        op.create_index(
            "ix_ticket_ratings_ticket_id",
            "ticket_ratings", ["ticket_id"],
        )
        op.create_index(
            "ix_ticket_ratings_customer_id",
            "ticket_ratings", ["customer_id"],
        )
        op.create_index(
            "ix_ticket_ratings_technician_id",
            "ticket_ratings", ["technician_id"],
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
    tables = set(_inspector().get_table_names())
    for table in (
        "ticket_ratings", "ticket_attachments", "ticket_comments"
    ):
        if table in tables:
            op.drop_table(table)
    if "is_internal" in _columns("ticket_history"):
        op.drop_column("ticket_history", "is_internal")
    ticket_columns = _columns("tickets")
    for name in (
        "completion_count", "last_reopen_reason",
        "reopened_at", "reopen_count",
    ):
        if name in ticket_columns:
            op.drop_column("tickets", name)
