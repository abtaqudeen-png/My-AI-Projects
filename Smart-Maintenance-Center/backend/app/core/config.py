
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

from pydantic import Field, SecretStr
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

    # Optional LLM assistant (phase 1: Cloudflare Workers AI over REST).
    # It activates only when AI_ENABLED is true, AI_PROVIDER is
    # "cloudflare", and both Cloudflare values below are set; otherwise
    # the assistant stays honestly disabled and the guided/manual flow
    # is untouched. The token is a secret: environment only, never
    # committed, logged, or returned by any status response.
    AI_ENABLED: bool = False
    AI_PROVIDER: str = ""
    AI_MODEL: str = "@cf/zai-org/glm-4.7-flash"
    AI_TIMEOUT_SECONDS: float = Field(default=15.0, gt=0, le=25)
    AI_MAX_OUTPUT_TOKENS: int = Field(default=1000, ge=50, le=2000)
    AI_DAILY_MESSAGE_LIMIT: int = Field(default=60, ge=1, le=1000)
    CLOUDFLARE_ACCOUNT_ID: str = ""
    CLOUDFLARE_API_TOKEN: SecretStr = SecretStr("")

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

    # Database. DATABASE_URL empty means "not set explicitly": the
    # resolver below then falls back to the local SQLite file (or to
    # Turso when its pair is set). Keeping empty distinct from the
    # default is what lets a Turso + explicit DATABASE_URL conflict
    # be rejected instead of silently picking one.
    DATABASE_URL: str = ""

    # Turso/libSQL remote-only (no embedded replica). Both variables
    # must be set together; the token is a secret and is never placed
    # in a URL, status response, log line, or error message.
    TURSO_DATABASE_URL: str = ""
    TURSO_AUTH_TOKEN: SecretStr = SecretStr("")

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()

# Explicit database kinds. Behaviour that used to be inferred from the
# dialect name (PRAGMA, BEGIN IMMEDIATE, directory creation, storage
# honesty) is keyed off this instead, because Turso also speaks the
# sqlite dialect but is a remote database.
DATABASE_KIND_LOCAL_SQLITE = "local_sqlite"
DATABASE_KIND_TURSO = "turso"
DATABASE_KIND_POSTGRES = "postgres"

DEFAULT_LOCAL_DATABASE_URL = (
    f"sqlite:///{(PROJECT_ROOT / 'data' / 'smart_maintenance.db').as_posix()}"
)


class DatabaseConfigError(ValueError):
    """Invalid database configuration. Messages name variables only;
    they never echo a URL, host, or token value."""


@dataclass(frozen=True)
class DatabaseConfig:
    kind: str
    # SQLAlchemy URL. For Turso this contains host + secure=true only;
    # the auth token travels separately in connect_args.
    sqlalchemy_url: str
    connect_args: dict = field(default_factory=dict, repr=False)

    @property
    def is_external(self) -> bool:
        return self.kind in (DATABASE_KIND_TURSO, DATABASE_KIND_POSTGRES)


def _secret_value(value) -> str:
    if value is None:
        return ""
    if isinstance(value, SecretStr):
        return value.get_secret_value().strip()
    return str(value).strip()


def build_turso_sqlalchemy_url(turso_database_url: str) -> str:
    """Validate a Turso/libSQL remote URL and build the SQLAlchemy URL.

    Accepts libsql://host[:port] (what `turso db show --url` prints)
    and the https:// / wss:// equivalents. Rejects local/file forms,
    embedded credentials or tokens, and non-root paths, so a local
    file can never be mistaken for the remote database.
    """
    raw = (turso_database_url or "").strip()
    parsed = urlparse(raw)
    scheme = parsed.scheme.lower()
    if scheme not in ("libsql", "https", "wss"):
        raise DatabaseConfigError(
            "TURSO_DATABASE_URL must be a remote libsql:// (or https://) "
            "URL; local/file/sqlite forms are not accepted."
        )
    if parsed.username or parsed.password:
        raise DatabaseConfigError(
            "TURSO_DATABASE_URL must not contain credentials; put the "
            "token in TURSO_AUTH_TOKEN only."
        )
    query = parsed.query.lower()
    if "auth" in query or "token" in query:
        raise DatabaseConfigError(
            "TURSO_DATABASE_URL must not contain a token; put it in "
            "TURSO_AUTH_TOKEN only."
        )
    host = (parsed.hostname or "").lower()
    if not host:
        raise DatabaseConfigError(
            "TURSO_DATABASE_URL must contain a remote host."
        )
    if (
        host in ("localhost", "127.0.0.1", "::1")
        or host.endswith(".local")
        or "." not in host
    ):
        raise DatabaseConfigError(
            "TURSO_DATABASE_URL must point at a remote host, not a "
            "local address."
        )
    if parsed.path not in ("", "/"):
        raise DatabaseConfigError(
            "TURSO_DATABASE_URL must not contain a path; the database "
            "is identified by its host."
        )
    try:
        port = parsed.port
    except ValueError:
        raise DatabaseConfigError(
            "TURSO_DATABASE_URL contains an invalid port."
        ) from None
    host_part = f"[{host}]" if ":" in host else host
    if port:
        host_part = f"{host_part}:{port}"
    return f"sqlite+libsql://{host_part}?secure=true"


def resolve_database_config(
    database_url: str = "",
    turso_database_url: str = "",
    turso_auth_token=None,
) -> DatabaseConfig:
    """Resolve the one database this process uses. Priority is explicit:

    1. Turso pair (TURSO_DATABASE_URL + TURSO_AUTH_TOKEN) -> remote
       libSQL. Half a pair is an error, and combining the pair with an
       explicit DATABASE_URL is an error (never a silent choice).
    2. Explicit DATABASE_URL -> Postgres (postgres://, postgresql://)
       or local SQLite (sqlite://...). Other schemes are an error.
    3. Neither -> the default local SQLite file (development/tests).
    """
    explicit_url = (database_url or "").strip()
    turso_url = (turso_database_url or "").strip()
    token = _secret_value(turso_auth_token)

    if bool(turso_url) != bool(token):
        missing = "TURSO_AUTH_TOKEN" if turso_url else "TURSO_DATABASE_URL"
        raise DatabaseConfigError(
            f"Incomplete Turso configuration: {missing} is missing. "
            "Set both TURSO_DATABASE_URL and TURSO_AUTH_TOKEN, or "
            "neither."
        )
    if turso_url and explicit_url:
        raise DatabaseConfigError(
            "Conflicting database configuration: TURSO_DATABASE_URL/"
            "TURSO_AUTH_TOKEN and DATABASE_URL are both set. Keep only "
            "one database configuration."
        )
    if turso_url:
        return DatabaseConfig(
            kind=DATABASE_KIND_TURSO,
            sqlalchemy_url=build_turso_sqlalchemy_url(turso_url),
            connect_args={"auth_token": token},
        )
    if explicit_url:
        scheme = explicit_url.split(":", 1)[0].lower()
        if scheme in ("postgres", "postgresql"):
            rest = explicit_url.split("://", 1)[1] if "://" in explicit_url else ""
            return DatabaseConfig(
                kind=DATABASE_KIND_POSTGRES,
                sqlalchemy_url=f"postgresql+psycopg://{rest}",
            )
        if scheme == "sqlite":
            return DatabaseConfig(
                kind=DATABASE_KIND_LOCAL_SQLITE,
                sqlalchemy_url=explicit_url,
            )
        raise DatabaseConfigError(
            "DATABASE_URL scheme is not supported; use sqlite:// for "
            "local SQLite, postgres:// for Postgres, or the "
            "TURSO_DATABASE_URL/TURSO_AUTH_TOKEN pair for Turso."
        )
    return DatabaseConfig(
        kind=DATABASE_KIND_LOCAL_SQLITE,
        sqlalchemy_url=DEFAULT_LOCAL_DATABASE_URL,
    )


def settings_database_config(current=None) -> DatabaseConfig:
    current = current if current is not None else settings
    return resolve_database_config(
        current.DATABASE_URL,
        current.TURSO_DATABASE_URL,
        current.TURSO_AUTH_TOKEN,
    )


def derive_storage_status(
    database_url: str,
    demo_mode: bool,
    vercel_env: str | None = None,
    database_kind: str | None = None,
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

    # Turso/Postgres are external and persistent even on Vercel. The
    # kind is explicit because Turso's URL also starts with sqlite+.
    if database_kind in (DATABASE_KIND_TURSO, DATABASE_KIND_POSTGRES) or (
        database_kind is None and scheme and not scheme.startswith("sqlite")
    ):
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
