"""Write-transaction helper that serializes ticket mutations.

On local SQLite and on Turso/libSQL every mutating ticket operation runs
inside ``BEGIN IMMEDIATE``: the write lock is taken *before* any data is
read, which makes read-modify-write sequences (workload counting, status
checks, reject-then-reassign) atomic and race-free. A competing writer
waits (local busy timeout; remote libSQL serializes writers server-side
with a single writer) instead of interleaving, then re-reads the
committed state. BEGIN IMMEDIATE through the libSQL dialect was verified
against a local libSQL file; remote behaviour under contention is bounded
by libSQL's interactive-transaction lock timeout, and the partial unique
index (one active assignment per ticket) remains the hard backstop either
way.

On Postgres the session transaction is used as-is; row locks are taken
by the callers through ``with_for_update`` where relevant.

The decision is keyed off the explicit database kind recorded on the
engine by the engine factory, not the dialect name (Turso also reports
the sqlite dialect). Engines built outside the factory (tests) fall
back to the dialect check.
"""

from contextlib import contextmanager

from sqlalchemy.orm import Session

from app.core.config import DATABASE_KIND_LOCAL_SQLITE, DATABASE_KIND_TURSO


def _uses_begin_immediate(bind) -> bool:
    if bind is None:
        return False
    kind = getattr(bind, "database_kind", None)
    if kind is not None:
        return kind in (DATABASE_KIND_LOCAL_SQLITE, DATABASE_KIND_TURSO)
    return bind.dialect.name == "sqlite"


@contextmanager
def write_transaction(db: Session):
    """Run the wrapped block in one serialized write transaction.

    Any transaction already open on the session (typically the read done by
    authentication) is committed first so the write lock can be acquired
    before fresh data is read. Callers must therefore pass ids, not ORM
    objects they still rely on, and re-fetch rows inside the block.

    On success the transaction is committed; on any exception everything is
    rolled back, so partial state (e.g. a rejection without its reassignment
    or notifications) can never persist.
    """
    if db.in_transaction():
        db.commit()

    if _uses_begin_immediate(db.get_bind()):
        db.connection().exec_driver_sql("BEGIN IMMEDIATE")

    # Drop identity-map state so reads inside the lock see committed data.
    db.expire_all()

    try:
        yield db
    except Exception:
        db.rollback()
        raise
    else:
        db.commit()
