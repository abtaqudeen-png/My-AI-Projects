"""phase 4: preventive plans, ticket costs/parts, ML review labels

Revision ID: b7d4e2f91a03
Revises: a91c4e7d2b60
Create Date: 2026-12-28

Phase 4 (final admin-recommendations phase):
- preventive_plans + preventive_occurrences (unique per plan/due
  cycle so opportunistic generation never duplicates a ticket).
- parts catalog + ticket_cost_entries (integer halalas, draft/
  approved, tracked-stock flag).
- tickets gain source/preventive links, cost visibility flag, and
  persisted ML suggestion + admin-reviewed ground-truth label fields.
  Legacy tickets keep source='customer' and no ML suggestion.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "b7d4e2f91a03"
down_revision: Union[str, Sequence[str], None] = "a91c4e7d2b60"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _inspector():
    return sa.inspect(op.get_bind())


def _columns(table: str) -> set[str]:
    if table not in _inspector().get_table_names():
        return set()
    return {c["name"] for c in _inspector().get_columns(table)}


def _timestamps():
    return [
        sa.Column(
            "created_at", sa.DateTime(timezone=True),
            server_default=sa.func.now(), nullable=False,
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True),
            server_default=sa.func.now(), nullable=False,
        ),
    ]


def upgrade() -> None:
    tables = set(_inspector().get_table_names())

    if "preventive_plans" not in tables:
        op.create_table(
            "preventive_plans",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("title", sa.String(150), nullable=False),
            sa.Column("maintenance_type", sa.String(50), nullable=False),
            sa.Column("building_number", sa.String(50), nullable=False),
            sa.Column("apartment_number", sa.String(50), nullable=True),
            sa.Column("customer_id", sa.Integer(), nullable=True),
            sa.Column(
                "frequency_kind",
                sa.Enum(
                    "WEEKLY", "MONTHLY", "QUARTERLY", "CUSTOM",
                    name="frequencykind", native_enum=False,
                ),
                nullable=False, server_default="MONTHLY",
            ),
            sa.Column(
                "interval_days", sa.Integer(), nullable=False,
                server_default="30",
            ),
            sa.Column(
                "next_due_at", sa.DateTime(timezone=True), nullable=False
            ),
            sa.Column(
                "preferred_technician_id", sa.Integer(), nullable=True
            ),
            sa.Column("checklist", sa.Text(), nullable=True),
            sa.Column("notes", sa.Text(), nullable=True),
            sa.Column(
                "is_active", sa.Boolean(), nullable=False,
                server_default=sa.true(),
            ),
            sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column(
                "last_generated_at", sa.DateTime(timezone=True),
                nullable=True,
            ),
            sa.Column("created_by", sa.Integer(), nullable=True),
            *_timestamps(),
            sa.ForeignKeyConstraint(["customer_id"], ["users.id"]),
            sa.ForeignKeyConstraint(
                ["preferred_technician_id"], ["users.id"]
            ),
            sa.ForeignKeyConstraint(["created_by"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(
            "ix_preventive_plans_id", "preventive_plans", ["id"]
        )
        op.create_index(
            "ix_preventive_plans_customer_id",
            "preventive_plans", ["customer_id"],
        )
        op.create_index(
            "ix_preventive_plans_next_due_at",
            "preventive_plans", ["next_due_at"],
        )
        op.create_index(
            "ix_preventive_plans_preferred_technician_id",
            "preventive_plans", ["preferred_technician_id"],
        )

    if "preventive_occurrences" not in tables:
        op.create_table(
            "preventive_occurrences",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("plan_id", sa.Integer(), nullable=False),
            sa.Column("due_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("ticket_id", sa.Integer(), nullable=True),
            sa.Column(
                "status",
                sa.Enum(
                    "GENERATED", "COMPLETED", "SKIPPED", "POSTPONED",
                    name="occurrencestatus", native_enum=False,
                ),
                nullable=False, server_default="GENERATED",
            ),
            sa.Column("skip_reason", sa.Text(), nullable=True),
            sa.Column(
                "generated_at", sa.DateTime(timezone=True), nullable=True
            ),
            sa.Column(
                "completed_at", sa.DateTime(timezone=True), nullable=True
            ),
            *_timestamps(),
            sa.ForeignKeyConstraint(
                ["plan_id"], ["preventive_plans.id"]
            ),
            sa.ForeignKeyConstraint(["ticket_id"], ["tickets.id"]),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint(
                "plan_id", "due_at",
                name="uq_preventive_occurrence_plan_due",
            ),
        )
        op.create_index(
            "ix_preventive_occurrences_id",
            "preventive_occurrences", ["id"],
        )
        op.create_index(
            "ix_preventive_occurrences_plan_id",
            "preventive_occurrences", ["plan_id"],
        )
        op.create_index(
            "ix_preventive_occurrences_ticket_id",
            "preventive_occurrences", ["ticket_id"],
        )

    if "parts" not in tables:
        op.create_table(
            "parts",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("name", sa.String(150), nullable=False),
            sa.Column(
                "default_price_halalas", sa.Integer(), nullable=False,
                server_default="0",
            ),
            sa.Column("stock_qty", sa.Integer(), nullable=True),
            sa.Column("low_stock_threshold", sa.Integer(), nullable=True),
            sa.Column(
                "is_active", sa.Boolean(), nullable=False,
                server_default=sa.true(),
            ),
            *_timestamps(),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_parts_id", "parts", ["id"])
        op.create_index("ix_parts_name", "parts", ["name"])

    if "ticket_cost_entries" not in tables:
        op.create_table(
            "ticket_cost_entries",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("ticket_id", sa.Integer(), nullable=False),
            sa.Column(
                "kind",
                sa.Enum(
                    "PART", "LABOR", "OTHER",
                    name="costkind", native_enum=False,
                ),
                nullable=False, server_default="PART",
            ),
            sa.Column("part_id", sa.Integer(), nullable=True),
            sa.Column("description", sa.String(200), nullable=False),
            sa.Column(
                "quantity", sa.Integer(), nullable=False,
                server_default="1",
            ),
            sa.Column(
                "unit_price_halalas", sa.Integer(), nullable=False,
                server_default="0",
            ),
            sa.Column(
                "total_halalas", sa.Integer(), nullable=False,
                server_default="0",
            ),
            sa.Column(
                "status",
                sa.Enum(
                    "DRAFT", "APPROVED",
                    name="coststatus", native_enum=False,
                ),
                nullable=False, server_default="DRAFT",
            ),
            sa.Column(
                "stock_decremented", sa.Boolean(), nullable=False,
                server_default=sa.false(),
            ),
            sa.Column("created_by", sa.Integer(), nullable=True),
            sa.Column("approved_by", sa.Integer(), nullable=True),
            sa.Column(
                "approved_at", sa.DateTime(timezone=True), nullable=True
            ),
            sa.Column("notes", sa.Text(), nullable=True),
            *_timestamps(),
            sa.ForeignKeyConstraint(["ticket_id"], ["tickets.id"]),
            sa.ForeignKeyConstraint(["part_id"], ["parts.id"]),
            sa.ForeignKeyConstraint(["created_by"], ["users.id"]),
            sa.ForeignKeyConstraint(["approved_by"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(
            "ix_ticket_cost_entries_id", "ticket_cost_entries", ["id"]
        )
        op.create_index(
            "ix_ticket_cost_entries_ticket_id",
            "ticket_cost_entries", ["ticket_id"],
        )
        op.create_index(
            "ix_ticket_cost_entries_part_id",
            "ticket_cost_entries", ["part_id"],
        )

    ticket_columns = _columns("tickets")
    additions = [
        ("source", sa.Column(
            "source", sa.String(20), nullable=False,
            server_default="customer",
        )),
        ("preventive_plan_id", sa.Column(
            "preventive_plan_id", sa.Integer(),
            sa.ForeignKey("preventive_plans.id", name="fk_tickets_preventive_plan"), nullable=True,
        )),
        ("preventive_occurrence_id", sa.Column(
            "preventive_occurrence_id", sa.Integer(),
            sa.ForeignKey("preventive_occurrences.id", name="fk_tickets_preventive_occurrence"), nullable=True,
        )),
        ("cost_visible_to_customer", sa.Column(
            "cost_visible_to_customer", sa.Boolean(), nullable=False,
            server_default=sa.false(),
        )),
        ("rules_category", sa.Column(
            "rules_category", sa.String(50), nullable=True)),
        ("ml_category", sa.Column(
            "ml_category", sa.String(50), nullable=True)),
        ("ml_category_ar", sa.Column(
            "ml_category_ar", sa.String(50), nullable=True)),
        ("ml_confidence", sa.Column(
            "ml_confidence", sa.Float(), nullable=True)),
        ("ml_low_confidence", sa.Column(
            "ml_low_confidence", sa.Boolean(), nullable=True)),
        ("ml_model_version", sa.Column(
            "ml_model_version", sa.String(80), nullable=True)),
        ("ml_final_label", sa.Column(
            "ml_final_label", sa.String(50), nullable=True)),
        ("ml_reviewed_by", sa.Column(
            "ml_reviewed_by", sa.Integer(),
            sa.ForeignKey("users.id", name="fk_tickets_ml_reviewed_by"), nullable=True,
        )),
        ("ml_reviewed_at", sa.Column(
            "ml_reviewed_at", sa.DateTime(timezone=True), nullable=True)),
        ("ml_review_note", sa.Column(
            "ml_review_note", sa.Text(), nullable=True)),
    ]
    # Batch mode: SQLite cannot ALTER-add FK columns directly.
    with op.batch_alter_table("tickets") as batch:
        for name, column in additions:
            if name not in ticket_columns:
                batch.add_column(column)
    # Legacy tickets: rules category is what rules/admin last set.
    op.get_bind().execute(sa.text(
        "UPDATE tickets SET rules_category = maintenance_type "
        "WHERE rules_category IS NULL"
    ))


def downgrade() -> None:
    ticket_columns = _columns("tickets")
    with op.batch_alter_table("tickets") as batch:
        for name in (
            "ml_review_note", "ml_reviewed_at", "ml_reviewed_by",
            "ml_final_label", "ml_model_version", "ml_low_confidence",
            "ml_confidence", "ml_category_ar", "ml_category",
            "rules_category", "cost_visible_to_customer",
            "preventive_occurrence_id", "preventive_plan_id", "source",
        ):
            if name in ticket_columns:
                batch.drop_column(name)
    tables = set(_inspector().get_table_names())
    for table in (
        "ticket_cost_entries", "parts",
        "preventive_occurrences", "preventive_plans",
    ):
        if table in tables:
            op.drop_table(table)
