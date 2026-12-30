"""System status: honest storage persistence for the signed-in UI.

Authenticated (the warning banner lives inside the app after login)
and secret-free: it reports only whether storage is persistent and
what kind it is, never the DATABASE_URL or any credential.
"""

import os

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.api.auth import get_current_user
from app.core.config import (
    derive_storage_status,
    settings,
    settings_database_config,
)
from app.models.user import User

router = APIRouter(prefix="/system", tags=["System"])


class SystemStatusResponse(BaseModel):
    demo_mode: bool
    storage_persistent: bool
    storage_kind: str
    message: str


@router.get("/status", response_model=SystemStatusResponse)
def system_status(
    current_user: User = Depends(get_current_user),
) -> SystemStatusResponse:
    # Read settings/environment at request time so the answer always
    # reflects the configuration this instance actually booted with.
    # Only the resolved kind and (for local SQLite) its path shape are
    # used; the Turso token and every URL stay out of the response.
    config = settings_database_config()
    return SystemStatusResponse(
        **derive_storage_status(
            config.sqlalchemy_url,
            settings.DEMO_MODE,
            os.environ.get("VERCEL"),
            database_kind=config.kind,
        )
    )
