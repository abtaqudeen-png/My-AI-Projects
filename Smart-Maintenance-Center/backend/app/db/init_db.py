from pathlib import Path

from sqlalchemy.engine import make_url

from app.core.config import DATABASE_KIND_LOCAL_SQLITE
from app.db.database import Base, database_config, engine

# Import every model so its table is registered on Base.metadata.
from app.models.audit_log import AuditLog  # noqa: F401
from app.models.costs import Part, TicketCostEntry  # noqa: F401
from app.models.preventive import PreventiveOccurrence, PreventivePlan  # noqa: F401
from app.models.ai_conversation import AiConversation, AiMessage  # noqa: F401
from app.models.emergency import EmergencyEvent  # noqa: F401
from app.models.human_handoff import HumanHandoffRequest  # noqa: F401
from app.models.notification import Notification  # noqa: F401
from app.models.ticket import Ticket  # noqa: F401
from app.models.ticket_assignment import TicketAssignment  # noqa: F401
from app.models.ticket_attachment import TicketAttachment  # noqa: F401
from app.models.ticket_comment import TicketComment  # noqa: F401
from app.models.ticket_history import TicketHistory  # noqa: F401
from app.models.ticket_rating import TicketRating  # noqa: F401
from app.models.user import User  # noqa: F401


def _ensure_sqlite_directory() -> None:
    # Only a local SQLite file has a directory to create; Turso is
    # remote (its URL also uses the sqlite dialect) and Postgres too.
    if database_config.kind != DATABASE_KIND_LOCAL_SQLITE:
        return
    url = make_url(database_config.sqlalchemy_url)
    if url.database not in (None, ":memory:"):
        Path(url.database).expanduser().parent.mkdir(parents=True, exist_ok=True)


def _is_already_exists(exc: Exception) -> bool:
    return "already exists" in str(exc).lower()


def _create_object(obj, bind) -> None:
    import time

    for attempt in range(10):
        try:
            obj.create(bind=bind, checkfirst=False)
            return
        except Exception as exc:
            message = str(exc).lower()
            if _is_already_exists(exc):
                return
            # A racing instance holds the single-writer lock; wait for
            # it instead of crashing this instance's cold start.
            if attempt < 9 and ("locked" in message or "busy" in message):
                time.sleep(0.2 * (attempt + 1))
                continue
            raise


def init_db(bind=None) -> None:
    """Create all database tables (Alembic remains the migration path for
    existing databases; this only creates tables that do not exist yet).

    Safe when several serverless instances cold-start together against
    one shared database (Turso): checkfirst reflection and CREATE are
    not atomic, so a racing instance may create a table/index between
    our check and our CREATE. That specific "already exists" outcome
    means the object we wanted is there, so it is ignored per object;
    every other error still propagates. Creating objects one by one
    also completes a schema left partial by an earlier crashed init.
    """
    _ensure_sqlite_directory()
    bind = engine if bind is None else bind
    # Fast path for the common cold start over a remote database: one
    # reflection query instead of checkfirst per table/index (dozens of
    # network round trips). Only missing tables are created, together
    # with their indexes, which also completes a partial schema.
    from sqlalchemy import inspect

    existing = set(inspect(bind).get_table_names())
    for table in Base.metadata.sorted_tables:
        if table.name in existing:
            continue
        _create_object(table, bind)
        for index in table.indexes:
            _create_object(index, bind)


if __name__ == "__main__":
    init_db()
    print("Database tables created successfully.")
