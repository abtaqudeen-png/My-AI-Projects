from logging.config import fileConfig
from pathlib import Path

from alembic import context
from sqlalchemy import engine_from_config, pool
from sqlalchemy.engine import make_url

from app.core.config import settings
from app.db.database import Base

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

# The application settings (DATABASE_URL from the environment / .env) are the
# single source of truth, overriding the placeholder in alembic.ini.
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL.replace("%", "%%"))

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _ensure_sqlite_directory() -> None:
    url = make_url(settings.DATABASE_URL)
    if url.get_dialect().name == "sqlite" and url.database not in (None, ":memory:"):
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
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
