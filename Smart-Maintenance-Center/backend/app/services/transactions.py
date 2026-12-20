"""Write-transaction helper that serializes ticket mutations.

SQLite is the deployment database, so every mutating ticket operation runs
inside ``BEGIN IMMEDIATE``: the write lock is taken *before* any data is read,
which makes read-modify-write sequences (workload counting, status checks,
reject-then-reassign) atomic and race-free. A competing writer waits on the
busy timeout instead of interleaving, then re-reads the committed state.

On other dialects the session transaction is used as-is; row locks are taken
by the callers through ``with_for_update`` where relevant.
"""

from contextlib import contextmanager

from sqlalchemy.orm import Session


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

    bind = db.get_bind()
    if bind is not None and bind.dialect.name == "sqlite":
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
