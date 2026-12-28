from pathlib import Path

from sqlalchemy.engine import make_url

from app.core.config import settings
from app.db.database import Base, engine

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
    url = make_url(settings.DATABASE_URL)
    if url.get_dialect().name == "sqlite" and url.database not in (None, ":memory:"):
        Path(url.database).expanduser().parent.mkdir(parents=True, exist_ok=True)


def init_db() -> None:
    """Create all database tables (Alembic remains the migration path for
    existing databases; this only creates tables that do not exist yet)."""
    _ensure_sqlite_directory()
    Base.metadata.create_all(bind=engine)


if __name__ == "__main__":
    init_db()
    print("Database tables created successfully.")
