"""Honest storage status + full display chain.

Production on Vercel without an external DATABASE_URL falls back to
per-instance /tmp SQLite, so the API must say storage is temporary
instead of implying permanence. These tests pin the derived status
(external / temporary serverless / local file), the no-store cache
header on /api responses, enriched assignment rows, numeric ticket
search, and the customer -> technician -> admin/completed chain.
"""

import pytest

from app.core.config import settings
from helpers import (
    PASSWORD,
    create_ticket,
    login,
    make_admin,
    make_technician,
)


@pytest.mark.parametrize(
    "database_url,demo_mode,vercel,persistent,kind",
    [
        # Vercel + /tmp SQLite (the live demo shape): temporary.
        ("sqlite:////tmp/smart_maintenance.db", True, "1", False,
         "temporary_serverless"),
        # SQLite file on Vercel is ephemeral even outside /tmp.
        ("sqlite:////var/task/data.db", False, "1", False,
         "temporary_serverless"),
        # External database: persistent even on Vercel.
        ("postgresql://user:secret-pass@db.example.com:5432/app",
         False, "1", True, "external_database"),
        # Local SQLite file: persistent, but only on this machine.
        ("sqlite:////home/user/data/smart_maintenance.db",
         False, None, True, "local_database"),
    ],
)
def test_system_status_derives_persistence_from_actual_config(
    client, db_session, monkeypatch,
    database_url, demo_mode, vercel, persistent, kind,
):
    admin = make_admin(db_session)
    headers = login(client, admin.username)
    monkeypatch.setattr(settings, "DATABASE_URL", database_url)
    monkeypatch.setattr(settings, "DEMO_MODE", demo_mode)
    if vercel is None:
        monkeypatch.delenv("VERCEL", raising=False)
    else:
        monkeypatch.setenv("VERCEL", vercel)

    response = client.get("/api/system/status", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["demo_mode"] is demo_mode
    assert body["storage_persistent"] is persistent
    assert body["storage_kind"] == kind
    assert body["message"]
    # No part of the connection string may leak.
    assert "secret-pass" not in response.text
    assert "db.example.com" not in response.text
    assert "/tmp/" not in response.text


def test_system_status_requires_authentication(client, db_session):
    assert client.get("/api/system/status").status_code == 401


def test_api_responses_are_private_no_store(client, db_session):
    admin = make_admin(db_session)
    headers = login(client, admin.username)
    ok = client.get("/api/tickets", headers=headers)
    assert ok.headers["cache-control"] == "private, no-store"
    missing = client.get("/api/tickets/999999", headers=headers)
    assert missing.status_code == 404
    assert missing.headers["cache-control"] == "private, no-store"


def test_full_chain_customer_technician_admin_and_completed(
    client, db_session
):
    admin = make_admin(db_session)
    technician = make_technician(db_session)
    admin_headers = login(client, admin.username)
    tech_headers = login(client, technician.username)

    # Admin creates the customer account; the customer then creates a
    # ticket that must show in every role's list.
    created_customer = client.post(
        "/api/admin/users/customers",
        json={
            "username": "chaincust",
            "full_name": "عميل السلسلة",
            "password": PASSWORD,
            "building_number": "7",
            "apartment_number": "3",
        },
        headers=admin_headers,
    )
    assert created_customer.status_code == 201, created_customer.text
    customer_headers = login(client, "chaincust")

    ticket = create_ticket(
        client,
        customer_headers,
        description="تسرب مياه أسفل مغسلة الحمام ويزداد عند فتح الصنبور",
        preferred_visit_at="2099-01-01T10:00:00Z",
    )
    ticket_id = ticket["id"]
    assert ticket["technician_id"] == technician.id

    # Read-back verification (what the frontend now does after POST).
    verified = client.get(f"/api/tickets/{ticket_id}", headers=customer_headers)
    assert verified.status_code == 200, verified.text
    assert verified.json()["id"] == ticket_id
    assert verified.json()["description"] == ticket["description"]
    assert verified.json()["customer_id"] == ticket["customer_id"]

    for headers in (customer_headers, tech_headers, admin_headers):
        listed = client.get("/api/tickets", headers=headers)
        assert ticket_id in [item["id"] for item in listed.json()]

    # Numeric search finds the ticket by its number.
    searched = client.get(
        "/api/tickets", params={"search": str(ticket_id)},
        headers=admin_headers,
    )
    assert [item["id"] for item in searched.json()] == [ticket_id]

    # Admin assignment log carries the ticket/customer context.
    assignments = client.get(
        "/api/admin/assignments", params={"ticket_id": ticket_id},
        headers=admin_headers,
    )
    assert assignments.status_code == 200, assignments.text
    row = assignments.json()[0]
    assert row["customer_name"] == "عميل السلسلة"
    assert row["ticket_status"] == "assigned"
    assert row["ticket_created_at"]
    assert row["preferred_visit_at"].startswith("2099-01-01")
    assert row["completed_at"] is None
    # Pre-existing fields stay.
    assert row["technician_name"] == technician.full_name
    assert row["ticket_title"]

    # Complete the work; the completed filter returns it with its time.
    for action in ("accept", "start", "complete"):
        done = client.post(
            f"/api/tickets/{ticket_id}/{action}", headers=tech_headers
        )
        assert done.status_code == 200, done.text

    for headers in (admin_headers, customer_headers):
        completed = client.get(
            "/api/tickets", params={"status": "completed"}, headers=headers
        )
        rows = [item for item in completed.json() if item["id"] == ticket_id]
        assert rows and rows[0]["completed_at"]

    assignments = client.get(
        "/api/admin/assignments", params={"ticket_id": ticket_id},
        headers=admin_headers,
    )
    row = assignments.json()[0]
    assert row["ticket_status"] == "completed"
    assert row["completed_at"]
