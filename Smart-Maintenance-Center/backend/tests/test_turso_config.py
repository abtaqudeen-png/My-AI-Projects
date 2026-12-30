"""Turso/libSQL remote-only configuration: priority, rejection, honesty.

No network and no real Turso account: these tests pin the resolver and
the status derivation. The token used here is a fake test value and
must never appear in a URL, status response, repr, or error message.
"""

import pytest
from pydantic import SecretStr

from app.core.config import (
    DATABASE_KIND_LOCAL_SQLITE,
    DATABASE_KIND_POSTGRES,
    DATABASE_KIND_TURSO,
    DatabaseConfigError,
    build_turso_sqlalchemy_url,
    derive_storage_status,
    resolve_database_config,
    settings,
)
from helpers import login, make_admin

FAKE_TOKEN = "fake-test-token-must-not-leak-0123456789"
TURSO_URL = "libsql://smart-maintenance-example.turso.io"


def test_turso_pair_resolves_remote_only_without_token_in_url():
    config = resolve_database_config("", TURSO_URL, FAKE_TOKEN)
    assert config.kind == DATABASE_KIND_TURSO
    assert config.is_external
    assert config.sqlalchemy_url == (
        "sqlite+libsql://smart-maintenance-example.turso.io?secure=true"
    )
    assert FAKE_TOKEN not in config.sqlalchemy_url
    assert config.connect_args == {"auth_token": FAKE_TOKEN}
    # Repr must not leak the token either.
    assert FAKE_TOKEN not in repr(config)


def test_turso_https_url_and_port_are_normalized():
    assert build_turso_sqlalchemy_url(
        "https://db-example.turso.io:443/"
    ) == "sqlite+libsql://db-example.turso.io:443?secure=true"


@pytest.mark.parametrize(
    "turso_url,token,missing",
    [
        (TURSO_URL, "", "TURSO_AUTH_TOKEN"),
        ("", FAKE_TOKEN, "TURSO_DATABASE_URL"),
        (TURSO_URL, SecretStr(""), "TURSO_AUTH_TOKEN"),
    ],
)
def test_half_turso_configuration_is_rejected(turso_url, token, missing):
    with pytest.raises(DatabaseConfigError) as excinfo:
        resolve_database_config("", turso_url, token)
    assert missing in str(excinfo.value)
    assert FAKE_TOKEN not in str(excinfo.value)


def test_turso_plus_explicit_database_url_is_rejected():
    with pytest.raises(DatabaseConfigError) as excinfo:
        resolve_database_config(
            "sqlite:////tmp/other.db", TURSO_URL, FAKE_TOKEN
        )
    assert "DATABASE_URL" in str(excinfo.value)
    assert FAKE_TOKEN not in str(excinfo.value)


@pytest.mark.parametrize(
    "bad_url",
    [
        "file:///tmp/local.db",
        "sqlite:////tmp/local.db",
        "libsql:///tmp/local.db",
        "libsql://localhost:8080",
        "libsql://127.0.0.1:8080",
        "libsql://db.local",
        "http://db-example.turso.io",
        "libsql://user:pass@db-example.turso.io",
        f"libsql://db-example.turso.io?authToken={FAKE_TOKEN}",
        "libsql://db-example.turso.io/some/path",
        "not-a-url",
    ],
)
def test_local_or_credentialed_turso_urls_are_rejected(bad_url):
    with pytest.raises(DatabaseConfigError) as excinfo:
        resolve_database_config("", bad_url, FAKE_TOKEN)
    assert FAKE_TOKEN not in str(excinfo.value)


def test_priority_postgres_sqlite_and_default():
    postgres = resolve_database_config(
        "postgres://user:pass@db.example.com:5432/app", "", ""
    )
    assert postgres.kind == DATABASE_KIND_POSTGRES
    assert postgres.sqlalchemy_url.startswith("postgresql+psycopg://")

    local = resolve_database_config("sqlite:////tmp/x.db", "", "")
    assert local.kind == DATABASE_KIND_LOCAL_SQLITE
    assert local.sqlalchemy_url == "sqlite:////tmp/x.db"

    default = resolve_database_config("", "", "")
    assert default.kind == DATABASE_KIND_LOCAL_SQLITE
    assert default.sqlalchemy_url.startswith("sqlite:///")
    assert "smart_maintenance.db" in default.sqlalchemy_url

    with pytest.raises(DatabaseConfigError):
        resolve_database_config("mysql://db.example.com/app", "", "")


def test_storage_status_turso_is_persistent_external_on_vercel():
    config = resolve_database_config("", TURSO_URL, FAKE_TOKEN)
    status = derive_storage_status(
        config.sqlalchemy_url,
        demo_mode=False,
        vercel_env="1",
        database_kind=config.kind,
    )
    assert status["storage_persistent"] is True
    assert status["storage_kind"] == "external_database"
    assert FAKE_TOKEN not in str(status)
    assert "turso.io" not in str(status)


def test_storage_status_without_turso_stays_temporary_on_vercel():
    status = derive_storage_status(
        "sqlite:////tmp/smart_maintenance.db",
        demo_mode=True,
        vercel_env="1",
        database_kind=DATABASE_KIND_LOCAL_SQLITE,
    )
    assert status["storage_persistent"] is False
    assert status["storage_kind"] == "temporary_serverless"


def test_system_status_endpoint_turso_no_token_leak(
    client, db_session, monkeypatch
):
    admin = make_admin(db_session)
    headers = login(client, admin.username)
    monkeypatch.setattr(settings, "DATABASE_URL", "")
    monkeypatch.setattr(settings, "TURSO_DATABASE_URL", TURSO_URL)
    monkeypatch.setattr(
        settings, "TURSO_AUTH_TOKEN", SecretStr(FAKE_TOKEN)
    )
    monkeypatch.setattr(settings, "DEMO_MODE", False)
    monkeypatch.setenv("VERCEL", "1")

    response = client.get("/api/system/status", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["storage_persistent"] is True
    assert body["storage_kind"] == "external_database"
    assert FAKE_TOKEN not in response.text
    assert "turso.io" not in response.text
