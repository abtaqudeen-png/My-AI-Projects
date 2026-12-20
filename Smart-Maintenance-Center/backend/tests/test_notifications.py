from helpers import (
    create_ticket,
    login,
    make_admin,
    make_customer,
    make_technician,
)


def test_assignment_notification_and_read_flow(client, db_session):
    make_admin(db_session)
    tech = make_technician(db_session, "tech1")
    make_customer(db_session, "cust1")
    cust_h = login(client, "cust1", "customer")
    tech_h = login(client, "tech1", "technician")

    ticket = create_ticket(client, cust_h)
    assert ticket["technician_id"] == tech.id

    notifications = client.get("/api/notifications", headers=tech_h).json()
    assert len(notifications) == 1
    note = notifications[0]
    assert note["type"] == "ticket_assigned"
    assert note["ticket_id"] == ticket["id"]
    assert note["is_read"] is False

    assert client.get(
        "/api/notifications/unread-count", headers=tech_h
    ).json() == {"unread_count": 1}

    # Another user cannot mark it read or see it.
    assert client.patch(
        f"/api/notifications/{note['id']}/read", headers=cust_h
    ).status_code == 404
    customer_notes = client.get("/api/notifications", headers=cust_h).json()
    assert all(n["id"] != note["id"] for n in customer_notes)

    read = client.patch(f"/api/notifications/{note['id']}/read", headers=tech_h)
    assert read.status_code == 200
    assert read.json()["is_read"] is True
    assert read.json()["read_at"] is not None
    assert client.get(
        "/api/notifications/unread-count", headers=tech_h
    ).json() == {"unread_count": 0}
    assert client.get(
        "/api/notifications", params={"unread_only": True}, headers=tech_h
    ).json() == []


def test_mark_all_read_and_customer_and_admin_notifications(client, db_session):
    make_admin(db_session)
    make_technician(db_session, "tech1")
    make_technician(db_session, "tech2")
    make_customer(db_session, "cust1")
    cust_h = login(client, "cust1", "customer")
    admin_h = login(client, "admin1", "admin")

    ticket = create_ticket(client, cust_h)
    tech_username = "tech1" if ticket["technician_id"] else "tech2"
    # Resolve which technician actually got it.
    users = client.get("/api/admin/users", headers=admin_h).json()
    tech_username = next(
        u["username"] for u in users if u["id"] == ticket["technician_id"]
    )
    tech_h = login(client, tech_username, "technician")
    url = f"/api/tickets/{ticket['id']}"

    client.post(f"{url}/accept", headers=tech_h)
    client.post(f"{url}/start", headers=tech_h)
    client.post(f"{url}/complete", headers=tech_h)

    customer_types = [
        n["type"]
        for n in client.get("/api/notifications", headers=cust_h).json()
    ]
    assert "ticket_assigned" in customer_types
    assert "ticket_accepted" in customer_types
    assert "ticket_started" in customer_types
    assert "ticket_completed" in customer_types

    admin_types = [
        n["type"]
        for n in client.get("/api/notifications", headers=admin_h).json()
    ]
    assert "ticket_created" in admin_types
    assert "ticket_completed" in admin_types

    marked = client.post("/api/notifications/read-all", headers=cust_h)
    assert marked.status_code == 200
    assert marked.json()["marked_read"] == len(customer_types)
    assert client.get(
        "/api/notifications/unread-count", headers=cust_h
    ).json() == {"unread_count": 0}
    # Marking again marks nothing.
    assert client.post(
        "/api/notifications/read-all", headers=cust_h
    ).json() == {"marked_read": 0}


def test_rejection_notifies_admin_and_customer_and_new_technician(
    client, db_session
):
    make_admin(db_session)
    tech1 = make_technician(db_session, "tech1")
    tech2 = make_technician(db_session, "tech2")
    make_customer(db_session, "cust1")
    cust_h = login(client, "cust1", "customer")
    admin_h = login(client, "admin1", "admin")

    ticket = create_ticket(client, cust_h)
    first_username = "tech1" if ticket["technician_id"] == tech1.id else "tech2"
    second_username = "tech2" if first_username == "tech1" else "tech1"
    first_h = login(client, first_username, "technician")
    second_h = login(client, second_username, "technician")

    client.post(
        f"/api/tickets/{ticket['id']}/reject",
        json={"reason": "مشغول ببلاغ عاجل"},
        headers=first_h,
    )

    admin_notes = client.get("/api/notifications", headers=admin_h).json()
    rejected = [n for n in admin_notes if n["type"] == "ticket_rejected"]
    assert rejected and "مشغول ببلاغ عاجل" in rejected[0]["message"]

    customer_notes = client.get("/api/notifications", headers=cust_h).json()
    reassigned = [n for n in customer_notes if n["type"] == "ticket_reassigned"]
    assert reassigned and "مشغول ببلاغ عاجل" in reassigned[0]["message"]

    second_notes = client.get("/api/notifications", headers=second_h).json()
    assert any(n["type"] == "ticket_assigned" for n in second_notes)


def test_notifications_require_login(client, db_session):
    assert client.get("/api/notifications").status_code == 401
    assert client.post("/api/notifications/read-all").status_code == 401
    assert client.patch("/api/notifications/1/read").status_code == 401
