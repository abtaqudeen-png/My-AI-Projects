"""Strict separation between roles and between records of the same role.

Regression context (2026-12-21): the owner created a customer "أحمد"
and a technician "علي" and saw one record's name mixed with the other's,
and asked for a real separator between admin / technicians / customers
and between customers themselves and technicians themselves. These tests
pin that separation in the backend (not just hidden UI).
"""

from datetime import datetime, timedelta, timezone

from helpers import (
    create_ticket,
    login,
    make_admin,
    make_customer,
    make_technician,
)


def _future():
    return (datetime.now(timezone.utc) + timedelta(hours=3)).isoformat()


def test_ahmed_customer_and_ali_technician_records_do_not_mix(
    client, db_session
):
    make_admin(db_session)
    admin_h = login(client, "admin1", "admin")

    ahmed = client.post(
        "/api/admin/users/customers",
        json={
            "username": "ahmed",
            "full_name": "أحمد",
            "password": "AhmedPassword123!",
            "building_number": "7",
            "apartment_number": "70",
        },
        headers=admin_h,
    )
    assert ahmed.status_code == 201, ahmed.text
    ali = client.post(
        "/api/admin/users/technicians",
        json={
            "username": "ali",
            "full_name": "علي",
            "password": "AliPassword123!",
            "building_number": "7",
            "apartment_number": "70",
        },
        headers=admin_h,
    )
    assert ali.status_code == 201, ali.text

    # Each created record carries its own username + full name + role.
    assert ahmed.json()["username"] == "ahmed"
    assert ahmed.json()["full_name"] == "أحمد"
    assert ahmed.json()["role"] == "customer"
    assert ali.json()["username"] == "ali"
    assert ali.json()["full_name"] == "علي"
    assert ali.json()["role"] == "technician"
    assert ahmed.json()["id"] != ali.json()["id"]

    # Role-filtered lists contain only that role's records, unmixed.
    technicians = client.get(
        "/api/admin/users", params={"role": "technician"}, headers=admin_h
    ).json()
    assert [(u["username"], u["full_name"]) for u in technicians] == [
        ("ali", "علي")
    ]
    customers = client.get(
        "/api/admin/users", params={"role": "customer"}, headers=admin_h
    ).json()
    assert [(u["username"], u["full_name"]) for u in customers] == [
        ("ahmed", "أحمد")
    ]

    # Fetching each record by id returns that record only.
    fetched_ali = client.get(
        f"/api/admin/users/{ali.json()['id']}", headers=admin_h
    ).json()
    assert fetched_ali["username"] == "ali"
    assert fetched_ali["full_name"] == "علي"
    fetched_ahmed = client.get(
        f"/api/admin/users/{ahmed.json()['id']}", headers=admin_h
    ).json()
    assert fetched_ahmed["username"] == "ahmed"
    assert fetched_ahmed["full_name"] == "أحمد"

    # Acting on Ali (status) does not touch Ahmed, and vice versa.
    disabled = client.patch(
        f"/api/admin/users/{ali.json()['id']}/status",
        json={"is_active": False},
        headers=admin_h,
    )
    assert disabled.json()["username"] == "ali"
    assert disabled.json()["is_active"] is False
    ahmed_after = client.get(
        f"/api/admin/users/{ahmed.json()['id']}", headers=admin_h
    ).json()
    assert ahmed_after["is_active"] is True

    # Each can log in only under his own account type.
    assert client.post(
        "/api/auth/login",
        json={
            "username": "ahmed",
            "password": "AhmedPassword123!",
            "building_number": "7",
            "apartment_number": "70",
            "role": "technician",
        },
    ).status_code == 403
    assert client.post(
        "/api/auth/login",
        json={
            "username": "ahmed",
            "password": "AhmedPassword123!",
            "building_number": "7",
            "apartment_number": "70",
            "role": "customer",
        },
    ).status_code == 200


def _two_customers_two_technicians(db_session):
    make_admin(db_session)
    tech1 = make_technician(db_session, "tech1")
    tech2 = make_technician(db_session, "tech2")
    cust1 = make_customer(db_session, "cust1")
    cust2 = make_customer(db_session, "cust2")
    return tech1, tech2, cust1, cust2


def test_customer_cannot_see_or_touch_another_customers_ticket(
    client, db_session
):
    _two_customers_two_technicians(db_session)
    cust1_h = login(client, "cust1", "customer")
    cust2_h = login(client, "cust2", "customer")
    ticket = create_ticket(client, cust1_h)
    url = f"/api/tickets/{ticket['id']}"

    assert client.get("/api/tickets", headers=cust2_h).json() == []
    assert client.get(url, headers=cust2_h).status_code == 404
    assert client.get(f"{url}/history", headers=cust2_h).status_code == 404
    assert (
        client.get(f"{url}/assignments", headers=cust2_h).status_code == 404
    )
    assert client.post(
        f"{url}/cancel", json={"reason": "ليس بلاغي"}, headers=cust2_h
    ).status_code == 404

    # The ticket is untouched for its owner.
    owner_view = client.get(url, headers=cust1_h)
    assert owner_view.status_code == 200
    assert owner_view.json()["status"] == ticket["status"]


def test_technician_cannot_see_or_act_on_another_technicians_ticket(
    client, db_session
):
    tech1, tech2, _, _ = _two_customers_two_technicians(db_session)
    cust_h = login(client, "cust1", "customer")
    ticket = create_ticket(client, cust_h)
    assigned = "tech1" if ticket["technician_id"] == tech1.id else "tech2"
    other = "tech2" if assigned == "tech1" else "tech1"
    other_h = login(client, other, "technician")
    url = f"/api/tickets/{ticket['id']}"

    assert client.get("/api/tickets", headers=other_h).json() == []
    assert client.get(url, headers=other_h).status_code == 404
    assert client.get(f"{url}/history", headers=other_h).status_code == 404
    assert (
        client.get(f"{url}/assignments", headers=other_h).status_code == 404
    )
    for action, payload in [
        ("accept", None),
        ("reject", {"reason": "ليس بلاغي"}),
        ("withdraw", {"reason": "ليس بلاغي"}),
        ("arrival", {"arrival_at": _future()}),
        ("start", None),
        ("complete", None),
    ]:
        response = client.post(
            f"{url}/{action}", json=payload, headers=other_h
        )
        assert response.status_code == 404, (action, response.text)

    # Still assigned to the original technician, unchanged.
    assigned_h = login(client, assigned, "technician")
    view = client.get(url, headers=assigned_h)
    assert view.status_code == 200
    assert view.json()["technician_id"] == ticket["technician_id"]
    assert view.json()["status"] == "assigned"


def test_notifications_are_private_per_user(client, db_session):
    _two_customers_two_technicians(db_session)
    cust1_h = login(client, "cust1", "customer")
    cust2_h = login(client, "cust2", "customer")
    create_ticket(client, cust1_h)

    cust1_notifications = client.get(
        "/api/notifications", headers=cust1_h
    ).json()
    assert cust1_notifications  # assignment notified the owner
    assert all(
        n["user_id"] == cust1_notifications[0]["user_id"]
        for n in cust1_notifications
    )

    # The other customer sees none of them and cannot mark them read.
    assert client.get("/api/notifications", headers=cust2_h).json() == []
    foreign_id = cust1_notifications[0]["id"]
    assert client.patch(
        f"/api/notifications/{foreign_id}/read", headers=cust2_h
    ).status_code == 404

    # Mark-all-read only affects the caller's own notifications.
    client.post("/api/notifications/read-all", headers=cust2_h)
    still_unread = client.get(
        "/api/notifications/unread-count", headers=cust1_h
    ).json()["unread_count"]
    assert still_unread == len(
        [n for n in cust1_notifications if not n["is_read"]]
    )


def test_only_admin_manages_accounts_and_admin_routes(client, db_session):
    tech1, _, cust1, _ = _two_customers_two_technicians(db_session)
    for username, role in [("cust1", "customer"), ("tech1", "technician")]:
        headers = login(client, username, role)
        assert client.get("/api/admin/users", headers=headers).status_code == 403
        assert client.get(
            f"/api/admin/users/{cust1.id}", headers=headers
        ).status_code == 403
        assert client.post(
            "/api/admin/users/customers",
            json={
                "username": "sneaky",
                "full_name": "متسلل",
                "password": "SneakyPassword123!",
            "building_number": "7",
            "apartment_number": "70",
            },
            headers=headers,
        ).status_code == 403
        assert client.patch(
            f"/api/admin/users/{tech1.id}/status",
            json={"is_active": False},
            headers=headers,
        ).status_code == 403
        assert client.patch(
            f"/api/admin/users/{tech1.id}/password",
            json={"new_password": "HijackedPassword123!"},
            headers=headers,
        ).status_code == 403
        assert client.get("/api/admin/stats", headers=headers).status_code == 403
        assert client.get(
            "/api/admin/assignments", headers=headers
        ).status_code == 403

    # Nobody was created, disabled or hijacked.
    admin_h = login(client, "admin1", "admin")
    users = client.get("/api/admin/users", headers=admin_h).json()
    assert "sneaky" not in [u["username"] for u in users]
    tech_after = client.get(
        f"/api/admin/users/{tech1.id}", headers=admin_h
    ).json()
    assert tech_after["is_active"] is True
    assert client.post(
        "/api/auth/login",
        json={
            "username": "tech1",
            "password": "HijackedPassword123!",
            "building_number": "7",
            "apartment_number": "70",
            "role": "technician",
        },
    ).status_code == 401
