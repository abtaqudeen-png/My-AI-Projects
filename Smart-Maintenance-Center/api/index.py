"""Vercel serverless entry point.

Vercel serves the built frontend (frontend/dist) as static files and
routes /api/* here (see vercel.json). The FastAPI app itself is the
same one used locally; only the database location differs: the
serverless filesystem is read-only except /tmp, so SQLite lives there
and its data is ephemeral (lost on cold starts). With DEMO_MODE=true
the demo accounts are re-seeded automatically on each cold start.
"""

import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

# Fall back to ephemeral /tmp SQLite only when no database is
# configured at all. If either Turso variable is present, never mask a
# half-finished Turso setup with temporary storage: the resolver then
# either uses Turso (both set) or fails loudly (only one set).
if (
    os.environ.get("VERCEL")
    and not os.environ.get("DATABASE_URL")
    and not os.environ.get("TURSO_DATABASE_URL")
    and not os.environ.get("TURSO_AUTH_TOKEN")
):
    os.environ["DATABASE_URL"] = "sqlite:////tmp/smart_maintenance.db"

from app.core.config import settings  # noqa: E402
from app.db.init_db import init_db  # noqa: E402
from app.main import app  # noqa: E402,F401

# Serverless runtimes may not deliver ASGI lifespan events, so create
# the tables (and demo seed) at import time as well; both are
# idempotent and also run from the lifespan handler locally.
init_db()
if settings.DEMO_MODE:
    from app.db.demo_seed import seed_demo_data

    seed_demo_data()
