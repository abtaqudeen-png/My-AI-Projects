
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    APP_NAME: str = "Smart Maintenance Center"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False

    # Security
    SECRET_KEY: str = Field(min_length=32)
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    ALGORITHM: str = "HS256"

    # Reserved AI assistant switches. No provider is implemented yet and
    # no AI API key is read anywhere; when the AI phase lands, its key
    # must come from the environment only (never committed).
    AI_ENABLED: bool = False
    AI_PROVIDER: str = ""

    # Demo deployment (e.g. Vercel with ephemeral /tmp SQLite): seed the
    # documented demo accounts on startup. Never enable with real data.
    DEMO_MODE: bool = False

    # Attachments. Default storage keeps bytes in the database blob so
    # the ephemeral demo works with no extra service; a future
    # external object-storage backend is selected here (env only)
    # without API/UI changes. Caps: 5MB per file, 20 per ticket.
    ATTACHMENT_STORAGE: str = "database"
    ATTACHMENT_MAX_BYTES: int = 5 * 1024 * 1024
    ATTACHMENT_MAX_PER_TICKET: int = 20

    # Technician work schedules are interpreted in this timezone.
    SCHEDULE_TIMEZONE: str = "Asia/Riyadh"

    # Customer reopen window after completion (admins: anytime).
    REOPEN_WINDOW_DAYS: int = 14

    # Ticket costs currency (amounts stored as integer halalas).
    CURRENCY: str = "SAR"

    # ML retrain gate: minimum admin-reviewed REAL tickets per
    # category before any retraining may even be considered (plus
    # held-out evaluation and explicit approval). No production
    # retraining happens in this phase.
    ML_RETRAIN_MIN_PER_CATEGORY: int = 50

    # SLA windows in minutes, per priority. Response = until a
    # technician accepts (or an admin assigns a critical/waiting
    # ticket); resolution = until the ticket is completed.
    # Defaults: urgent 15m/4h, high 1h/24h, normal 4h/72h, low 24h/7d.
    SLA_URGENT_RESPONSE_MINUTES: int = 15
    SLA_URGENT_RESOLUTION_MINUTES: int = 240
    SLA_HIGH_RESPONSE_MINUTES: int = 60
    SLA_HIGH_RESOLUTION_MINUTES: int = 1440
    SLA_NORMAL_RESPONSE_MINUTES: int = 240
    SLA_NORMAL_RESOLUTION_MINUTES: int = 4320
    SLA_LOW_RESPONSE_MINUTES: int = 1440
    SLA_LOW_RESOLUTION_MINUTES: int = 10080

    # Comma-separated frontend origins allowed by CORS (local dev defaults).
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    # Database
    DATABASE_URL: str = (
        f"sqlite:///{(PROJECT_ROOT / 'data' / 'smart_maintenance.db').as_posix()}"
    )

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()


def derive_storage_status(
    database_url: str,
    demo_mode: bool,
    vercel_env: str | None = None,
) -> dict:
    """Honest persistence flag derived from the *actual* configuration.

    DEMO_MODE alone says nothing about durability: an external
    database is persistent even on Vercel, while SQLite on Vercel (or
    under /tmp, or in memory) lives in one serverless instance and is
    lost on cold starts -- parallel instances can even disagree. A
    local SQLite file is persistent, but only on that machine. The
    connection string itself is never included in the result.
    """
    url = (database_url or "").strip()
    scheme = url.split(":", 1)[0].lower() if ":" in url else ""
    on_vercel = (vercel_env or "").strip().lower() not in (
        "", "0", "false", "no",
    )

    if scheme and not scheme.startswith("sqlite"):
        return {
            "demo_mode": demo_mode,
            "storage_persistent": True,
            "storage_kind": "external_database",
            "message": (
                "قاعدة بيانات خارجية دائمة مربوطة، لكن وضع العرض "
                "التجريبي ما زال مفعّلًا."
                if demo_mode
                else "الحفظ دائم في قاعدة بيانات خارجية."
            ),
        }

    # SQLite path: sqlite:////abs/path, sqlite:///relative, sqlite://
    path = url.split("://", 1)[1] if "://" in url else ""
    path = path.split("?", 1)[0]
    # sqlite:////tmp/x.db leaves "//tmp/x.db"; normalize the slashes.
    normalized = "/" + path.lstrip("/")
    in_memory = not url or path.lstrip("/") in ("", ":memory:")
    under_tmp = normalized == "/tmp" or normalized.startswith("/tmp/")
    if in_memory or under_tmp or on_vercel:
        return {
            "demo_mode": demo_mode,
            "storage_persistent": False,
            "storage_kind": "temporary_serverless",
            "message": (
                "حفظ مؤقت تجريبي: قد تُفقد البلاغات عند إعادة تشغيل "
                "الخادم حتى تُربط قاعدة بيانات دائمة."
            ),
        }

    return {
        "demo_mode": demo_mode,
        "storage_persistent": True,
        "storage_kind": "local_database",
        "message": (
            "الحفظ دائم محليًا في ملف قاعدة بيانات على هذا الجهاز فقط."
        ),
    }
