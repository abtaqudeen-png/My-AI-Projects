from sqlalchemy import create_engine, event
from sqlalchemy.orm import declarative_base, sessionmaker

from app.core.config import (
    DATABASE_KIND_LOCAL_SQLITE,
    DATABASE_KIND_TURSO,
    DatabaseConfig,
    settings,
    settings_database_config,
)


def _ensure_libsql_binary() -> None:
    """sqlalchemy-libsql 0.2.0's DBAPI (libsql-experimental) lacks the
    DB-API ``Binary`` constructor SQLAlchemy's LargeBinary bind
    processor requires, so attachment blobs would fail on Turso.
    ``bytes`` is exactly what the driver accepts/returns for blobs
    (verified locally against a libSQL file)."""
    import libsql_experimental

    if not hasattr(libsql_experimental, "Binary"):
        libsql_experimental.Binary = bytes


def create_engine_from_config(config: DatabaseConfig, **overrides):
    """The single engine factory for the app and Alembic.

    Keyed off the explicit database kind, never the dialect name:
    Turso speaks the sqlite dialect but is remote, so it must not get
    local-file treatment (check_same_thread, directory creation), and
    its auth token is passed via connect_args, never in the URL.
    """
    connect_args = dict(config.connect_args)
    engine_kwargs = {}
    if config.kind == DATABASE_KIND_LOCAL_SQLITE:
        connect_args.update({"check_same_thread": False, "timeout": 30})
    elif config.kind == DATABASE_KIND_TURSO:
        _ensure_libsql_binary()
        # Remote connections idle between serverless requests; verify
        # pooled connections instead of failing the first request.
        engine_kwargs = {"pool_pre_ping": True, "pool_recycle": 300}
    else:  # Postgres
        engine_kwargs = {"pool_pre_ping": True, "pool_recycle": 300}
    engine_kwargs.update(overrides)

    engine = create_engine(
        config.sqlalchemy_url,
        connect_args=connect_args,
        echo=settings.DEBUG,
        **engine_kwargs,
    )
    # Explicit kind for transaction handling (see services/transactions).
    engine.database_kind = config.kind

    if config.kind in (DATABASE_KIND_LOCAL_SQLITE, DATABASE_KIND_TURSO):

        @event.listens_for(engine, "connect")
        def enable_foreign_keys(dbapi_connection, connection_record):
            cursor = dbapi_connection.cursor()
            # FK enforcement is off by default in SQLite/libSQL and is
            # per-connection. Verified on a local libSQL file through
            # this dialect; on remote Turso it is attempted on every
            # new connection the same way.
            cursor.execute("PRAGMA foreign_keys=ON")
            if config.kind == DATABASE_KIND_LOCAL_SQLITE:
                # Writers queue on the lock instead of failing with
                # "database is locked" while another transaction holds
                # BEGIN IMMEDIATE. (Remote libSQL serializes writers
                # server-side, so no busy timeout is set there.)
                cursor.execute("PRAGMA busy_timeout=30000")
            cursor.close()

    return engine


# Resolved once at import: an incomplete/conflicting configuration
# fails loudly here instead of silently falling back to ephemeral
# storage. The token never appears in the URL or any message.
database_config = settings_database_config()
engine = create_engine_from_config(database_config)

# Database sessions
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

# Base class for database models
Base = declarative_base()


# Database dependency for FastAPI
def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()
