from logging.config import fileConfig
from pathlib import Path

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import make_url

from app.core.config import DATABASE_KIND_LOCAL_SQLITE, settings_database_config
from app.db.database import Base, create_engine_from_config

# Import every model so autogenerate sees the full metadata.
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

config = context.config

# The resolved application database configuration (Turso pair, or
# DATABASE_URL, or the local SQLite default) is the single source of
# truth, overriding the placeholder in alembic.ini. The Turso token is
# never written into the Alembic URL/config; online migrations get it
# through the same engine factory as the app (connect_args only).
database_config = settings_database_config()
config.set_main_option(
    "sqlalchemy.url", database_config.sqlalchemy_url.replace("%", "%%")
)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _ensure_sqlite_directory() -> None:
    if database_config.kind != DATABASE_KIND_LOCAL_SQLITE:
        return
    url = make_url(database_config.sqlalchemy_url)
    if url.database not in (None, ":memory:"):
        Path(url.database).expanduser().parent.mkdir(parents=True, exist_ok=True)


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    _ensure_sqlite_directory()
    connectable = create_engine_from_config(
        database_config, poolclass=pool.NullPool
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
