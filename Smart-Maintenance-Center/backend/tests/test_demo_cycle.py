"""Demo accounts + full customer -> admin -> technician cycle.

Regression coverage for the portfolio walkthrough: the three demo
logins must always work (even after a demo password was changed or an
account disabled), a customer ticket must be visible to the customer,
the admin and the assigned technician, and switching accounts must
not invalidate the other sessions.
"""

import jwt

from app.core.config import settings
from app.core.security import hash_password
from app.db.demo_seed import DEMO_ACCOUNTS, seed_demo_data
from app.models.user import User, UserRole
from helpers import ticket_payload


def _login(client, username, password, role):
    response = client.post(
        "/api/auth/login",
        json={"username": username, "password": password, "role": role},
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def _demo_headers(client):
    return {
        role.value: _login(client, username, password, role.value)
        for username, _name, role, password in DEMO_ACCOUNTS
    }


def test_seed_repairs_changed_password_disabled_and_wrong_role(
    client, db_session
):
    # Simulate drift: customer password changed, technician disabled,
    # admin role tampered with.
    db_session.add_all(
        [
            User(
                username="customer",
                full_name="اسم قديم",
                hashed_password=hash_password("ChangedPassword123!"),
                role=UserRole.CUSTOMER,
                is_active=True,
            ),
            User(
                username="technician",
                full_name="فني",
                hashed_password=hash_password("ChangedPassword123!"),
                role=UserRole.TECHNICIAN,
                is_active=False,
            ),
            User(
                username="admin",
                full_name="مدير",
                hashed_password=hash_password("ChangedPassword123!"),
                role=UserRole.CUSTOMER,
                is_active=True,
            ),
        ]
    )
    db_session.commit()

    seed_demo_data(db_session)
    seed_demo_data(db_session)  # idempotent

    headers = _demo_headers(client)
    for role, header in headers.items():
        me = client.get("/api/auth/me", headers=header)
        assert me.status_code == 200, me.text
        assert me.json()["role"] == role
    customer = (
        db_session.query(User).filter(User.username == "customer").one()
    )
    assert customer.building_number == "1"
    assert customer.apartment_number == "101"


def test_demo_accounts_endpoint_only_in_demo_mode(client, db_session, monkeypatch):
    monkeypatch.setattr(settings, "DEMO_MODE", False)
    off = client.get("/api/auth/demo-accounts")
    assert off.status_code == 200
    assert off.json() == {"enabled": False, "accounts": []}

    monkeypatch.setattr(settings, "DEMO_MODE", True)
    on = client.get("/api/auth/demo-accounts")
    assert on.json()["enabled"] is True
    assert [a["username"] for a in on.json()["accounts"]] == [
        "admin",
        "technician",
        "customer",
    ]
    # One easy shared demo password for every role.
    assert {a["password"] for a in on.json()["accounts"]} == {"12345678"}


def test_full_cycle_customer_admin_technician(client, db_session):
    seed_demo_data(db_session)
    headers = _demo_headers(client)

    created = client.post(
        "/api/tickets",
        json=ticket_payload(
            description="تسرب مياه أسفل مغسلة الحمام ويزداد عند فتح الصنبور"
        ),
        headers=headers["customer"],
    )
    assert created.status_code == 201, created.text
    ticket = created.json()
    ticket_id = ticket["id"]
    # Auto-assigned to the only technician; admin can see it assigned.
    assert ticket["technician_name"]

    customer_list = client.get("/api/tickets", headers=headers["customer"])
    assert ticket_id in [t["id"] for t in customer_list.json()]

    admin_list = client.get("/api/tickets", headers=headers["admin"])
    assert ticket_id in [t["id"] for t in admin_list.json()]
    admin_view = client.get(
        f"/api/tickets/{ticket_id}", headers=headers["admin"]
    )
    assert admin_view.json()["status"] == "assigned"

    tech_list = client.get("/api/tickets", headers=headers["technician"])
    assert ticket_id in [t["id"] for t in tech_list.json()]

    accepted = client.post(
        f"/api/tickets/{ticket_id}/accept", headers=headers["technician"]
    )
    assert accepted.status_code == 200, accepted.text
    started = client.post(
        f"/api/tickets/{ticket_id}/start", headers=headers["technician"]
    )
    assert started.status_code == 200, started.text
    completed = client.post(
        f"/api/tickets/{ticket_id}/complete", headers=headers["technician"]
    )
    assert completed.status_code == 200, completed.text
    assert completed.json()["status"] == "completed"

    # Admin and customer both follow the final state.
    for role in ("admin", "customer"):
        view = client.get(f"/api/tickets/{ticket_id}", headers=headers[role])
        assert view.json()["status"] == "completed"


def test_admin_assigns_waiting_sample_ticket(client, db_session):
    seed_demo_data(db_session)
    headers = _demo_headers(client)
    waiting = [
        t
        for t in client.get("/api/tickets", headers=headers["admin"]).json()
        if t["status"] == "new"
    ]
    assert waiting, "seeded sample ticket should wait for assignment"
    assigned = client.post(
        f"/api/tickets/{waiting[0]['id']}/assign", headers=headers["admin"]
    )
    assert assigned.status_code == 200, assigned.text
    assert assigned.json()["status"] == "assigned"
    tech_ids = [
        t["id"]
        for t in client.get("/api/tickets", headers=headers["technician"]).json()
    ]
    assert waiting[0]["id"] in tech_ids


def test_switching_accounts_keeps_other_sessions_valid(client, db_session):
    seed_demo_data(db_session)
    headers = _demo_headers(client)
    # Repeatedly interleave the three sessions, as account switching in
    # the browser does; none may be invalidated by the others.
    for _ in range(3):
        for role in ("customer", "technician", "admin"):
            me = client.get("/api/auth/me", headers=headers[role])
            assert me.status_code == 200, me.text
            assert me.json()["role"] == role


def test_token_subject_is_username_and_role_bound(client, db_session):
    seed_demo_data(db_session)
    response = client.post(
        "/api/auth/login",
        json={
            "username": "Customer",  # case-insensitive username
            "password": "12345678",
            "role": "customer",
        },
    )
    assert response.status_code == 200, response.text
    payload = jwt.decode(
        response.json()["access_token"],
        settings.SECRET_KEY,
        algorithms=[settings.ALGORITHM],
        options={"verify_exp": False},
    )
    assert payload["sub"] == "user:customer"
    assert payload["role"] == "customer"

    # If the account's role changes under a live session, the old token
    # must stop working instead of carrying the old permissions.
    headers = {
        "Authorization": f"Bearer {response.json()['access_token']}"
    }
    customer = (
        db_session.query(User).filter(User.username == "customer").one()
    )
    customer.role = UserRole.TECHNICIAN
    db_session.commit()
    assert client.get("/api/auth/me", headers=headers).status_code == 401
