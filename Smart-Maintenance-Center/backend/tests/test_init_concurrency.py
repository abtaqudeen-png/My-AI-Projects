"""Initialization must be idempotent and safe when several serverless
instances cold-start together against one shared database (Turso).

Regression: parallel Base.metadata.create_all on a fresh libSQL
database raised "table ... already exists" in most instances, and
parallel demo seeding raised UNIQUE constraint failures; on Vercel
that crashed import-time init and the API returned errors.
"""

import threading

from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

from app.db.database import Base
from app.db.demo_seed import seed_demo_data
from app.db.init_db import init_db
from app.models.ticket import Ticket
from app.models.user import User


def _run_parallel(fn, count=6):
    errors = []

    def worker():
        try:
            fn()
        except Exception as exc:  # noqa: BLE001 - collected for assert
            errors.append(repr(exc))

    threads = [threading.Thread(target=worker) for _ in range(count)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return errors


def test_parallel_init_on_fresh_libsql_file(tmp_path):
    url = f"sqlite+libsql:///{tmp_path}/fresh.db"

    def cold_start():
        engine = create_engine(url)
        try:
            init_db(bind=engine)
        finally:
            engine.dispose()

    assert _run_parallel(cold_start) == []

    engine = create_engine(url)
    tables = set(inspect(engine).get_table_names())
    assert tables == set(Base.metadata.tables)
    engine.dispose()

    # And again over the now-existing schema (partial/complete state
    # left by the first wave must be completed, not crash).
    assert _run_parallel(cold_start) == []


def test_parallel_demo_seed_is_race_safe(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path}/seed.db",
        connect_args={"check_same_thread": False, "timeout": 30},
    )
    init_db(bind=engine)
    sessions = sessionmaker(bind=engine, autoflush=False)

    def seed():
        db = sessions()
        try:
            seed_demo_data(db=db)
        finally:
            db.close()

    assert _run_parallel(seed) == []

    db = sessions()
    try:
        assert db.query(User).count() == 3
        assert db.query(Ticket).count() == 1
    finally:
        db.close()
        engine.dispose()
