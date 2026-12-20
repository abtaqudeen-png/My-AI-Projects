from datetime import datetime, timedelta, timezone

from helpers import (
    create_ticket,
    login,
    make_admin,
    make_customer,
    make_technician,
)


def future(hours=3):
    return (datetime.now(timezone.utc) + timedelta(hours=hours)).isoformat()


def setup_basic(db_session):
    admin = make_admin(db_session)
    tech1 = make_technician(db_session, "tech1")
    tech2 = make_technician(db_session, "tech2")
    customer = make_customer(db_session, "cust1")
    return admin, tech1, tech2, customer


def test_create_ticket_auto_assigns_and_lists_are_scoped(client, db_session):
    admin, tech1, tech2, customer = setup_basic(db_session)
    other_customer = make_customer(db_session, "cust2")
    cust_h = login(client, "cust1", "customer")
    admin_h = login(client, "admin1", "admin")

    ticket = create_ticket(client, cust_h)
    assert ticket["status"] == "assigned"
    assert ticket["technician_id"] in (tech1.id, tech2.id)
    assert ticket["customer_id"] == customer.id
    assert ticket["customer_name"] == customer.full_name
    assert ticket["technician_name"]

    assigned_username = "tech1" if ticket["technician_id"] == tech1.id else "tech2"
    other_username = "tech2" if assigned_username == "tech1" else "tech1"
    tech_h = login(client, assigned_username, "technician")
    other_tech_h = login(client, other_username, "technician")
    other_cust_h = login(client, "cust2", "customer")

    assert [t["id"] for t in client.get("/api/tickets", headers=cust_h).json()] == [ticket["id"]]
    assert [t["id"] for t in client.get("/api/tickets", headers=tech_h).json()] == [ticket["id"]]
    assert client.get("/api/tickets", headers=other_tech_h).json() == []
    assert client.get("/api/tickets", headers=other_cust_h).json() == []
    assert [t["id"] for t in client.get("/api/tickets", headers=admin_h).json()] == [ticket["id"]]

    # Ownership: invisible tickets are 404, not leaked.
    assert client.get(f"/api/tickets/{ticket['id']}", headers=other_cust_h).status_code == 404
    assert client.get(f"/api/tickets/{ticket['id']}", headers=other_tech_h).status_code == 404
    assert client.get(f"/api/tickets/{ticket['id']}/history", headers=other_cust_h).status_code == 404
    assert client.get("/api/tickets").status_code == 401
    assert client.get("/api/tickets/99999", headers=admin_h).status_code == 404


def test_only_customer_can_create_ticket(client, db_session):
    setup_basic(db_session)
    for username, role in [("tech1", "technician"), ("admin1", "admin")]:
        headers = login(client, username, role)
        response = client.post(
            "/api/tickets",
            json={
                "title": "بلاغ تجريبي",
                "description": "وصف كافٍ للبلاغ التجريبي",
                "maintenance_type": "electrical",
                "building_number": "1",
                "apartment_number": "2",
            },
            headers=headers,
        )
        assert response.status_code == 403


def test_ticket_waits_without_technician_then_assigns_when_one_is_created(
    client, db_session
):
    make_admin(db_session)
    make_customer(db_session, "cust1")
    make_technician(db_session, "inactive_tech", is_active=False)
    cust_h = login(client, "cust1", "customer")
    admin_h = login(client, "admin1", "admin")

    ticket = create_ticket(client, cust_h)
    assert ticket["status"] == "new"  # waiting for assignment
    assert ticket["technician_id"] is None

    # Manual admin assignment attempt fails clearly while nobody is eligible.
    response = client.post(f"/api/tickets/{ticket['id']}/assign", headers=admin_h)
    assert response.status_code == 409
    assert "فني" in response.json()["detail"]

    # Creating a technician automatically assigns waiting tickets.
    created = client.post(
        "/api/admin/users/technicians",
        json={
            "username": "newtech",
            "full_name": "فني جديد",
            "password": "TechnicianPass123!",
        },
        headers=admin_h,
    )
    assert created.status_code == 201
    refreshed = client.get(f"/api/tickets/{ticket['id']}", headers=admin_h).json()
    assert refreshed["status"] == "assigned"
    assert refreshed["technician_id"] == created.json()["id"]


def test_full_lifecycle_accept_arrival_start_complete(client, db_session):
    admin, tech1, tech2, customer = setup_basic(db_session)
    cust_h = login(client, "cust1", "customer")
    ticket = create_ticket(client, cust_h)
    tech_username = "tech1" if ticket["technician_id"] == tech1.id else "tech2"
    tech_h = login(client, tech_username, "technician")
    url = f"/api/tickets/{ticket['id']}"

    # Invalid order is rejected.
    assert client.post(f"{url}/start", headers=tech_h).status_code == 409
    assert client.post(f"{url}/complete", headers=tech_h).status_code == 409
    assert client.post(
        f"{url}/arrival", json={"arrival_at": future()}, headers=tech_h
    ).status_code == 409
    assert client.post(
        f"{url}/withdraw", json={"reason": "ظرف طارئ"}, headers=tech_h
    ).status_code == 409

    accepted = client.post(f"{url}/accept", headers=tech_h)
    assert accepted.status_code == 200
    assert accepted.json()["status"] == "accepted"
    assert client.post(f"{url}/accept", headers=tech_h).status_code == 409
    assert client.post(
        f"{url}/reject", json={"reason": "لا أستطيع"}, headers=tech_h
    ).status_code == 409

    past = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    assert client.post(
        f"{url}/arrival", json={"arrival_at": past}, headers=tech_h
    ).status_code == 400
    arrival = client.post(
        f"{url}/arrival", json={"arrival_at": future()}, headers=tech_h
    )
    assert arrival.status_code == 200
    assert arrival.json()["arrival_at"] is not None

    started = client.post(f"{url}/start", headers=tech_h)
    assert started.json()["status"] == "in_progress"
    assert started.json()["started_at"] is not None

    completed = client.post(f"{url}/complete", headers=tech_h)
    assert completed.json()["status"] == "completed"
    assert completed.json()["completed_at"] is not None

    history = client.get(f"{url}/history", headers=cust_h).json()
    assert [entry["event_type"] for entry in history] == [
        "created", "assigned", "accepted", "arrival_scheduled",
        "started", "completed",
    ]
    assert history[0]["from_status"] is None
    assert history[-1]["to_status"] == "completed"

    assignments = client.get(f"{url}/assignments", headers=cust_h).json()
    assert len(assignments) == 1
    assert assignments[0]["status"] == "completed"
    assert assignments[0]["closed_at"] is not None


def test_reject_with_reason_reassigns_and_preserves_attempts(client, db_session):
    admin, tech1, tech2, customer = setup_basic(db_session)
    cust_h = login(client, "cust1", "customer")
    admin_h = login(client, "admin1", "admin")
    ticket = create_ticket(client, cust_h)
    first_id = ticket["technician_id"]
    first_username = "tech1" if first_id == tech1.id else "tech2"
    second_username = "tech2" if first_username == "tech1" else "tech1"
    second_id = tech2.id if first_id == tech1.id else tech1.id
    first_h = login(client, first_username, "technician")
    url = f"/api/tickets/{ticket['id']}"

    # Reason is mandatory.
    assert client.post(f"{url}/reject", json={}, headers=first_h).status_code == 422
    assert client.post(
        f"{url}/reject", json={"reason": "  "}, headers=first_h
    ).status_code == 422

    rejected = client.post(
        f"{url}/reject",
        json={"reason": "لدي بلاغات عاجلة أخرى"},
        headers=first_h,
    )
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "assigned"
    assert rejected.json()["technician_id"] == second_id

    # The rejecting technician no longer sees the ticket.
    assert client.get(url, headers=first_h).status_code == 404

    assignments = client.get(f"{url}/assignments", headers=admin_h).json()
    assert len(assignments) == 2
    assert assignments[0]["technician_id"] == first_id
    assert assignments[0]["status"] == "rejected"
    assert assignments[0]["response_reason"] == "لدي بلاغات عاجلة أخرى"
    assert assignments[1]["technician_id"] == second_id
    assert assignments[1]["status"] == "pending"

    history = client.get(f"{url}/history", headers=admin_h).json()
    events = [entry["event_type"] for entry in history]
    assert events == ["created", "assigned", "rejected", "assigned"]

    # Second technician can continue normally.
    second_h = login(client, second_username, "technician")
    assert client.post(f"{url}/accept", headers=second_h).status_code == 200


def test_reject_by_only_technician_waits_and_never_returns_to_him(
    client, db_session
):
    make_admin(db_session)
    tech = make_technician(db_session, "onlytech")
    make_customer(db_session, "cust1")
    cust_h = login(client, "cust1", "customer")
    admin_h = login(client, "admin1", "admin")
    tech_h = login(client, "onlytech", "technician")

    ticket = create_ticket(client, cust_h)
    assert ticket["technician_id"] == tech.id
    url = f"/api/tickets/{ticket['id']}"

    rejected = client.post(
        f"{url}/reject", json={"reason": "خارج نطاق تخصصي"}, headers=tech_h
    )
    assert rejected.json()["status"] == "new"
    assert rejected.json()["technician_id"] is None

    # Even a manual admin assignment must not return it to the rejecter.
    assert client.post(f"{url}/assign", headers=admin_h).status_code == 409

    created = client.post(
        "/api/admin/users/technicians",
        json={
            "username": "anothertech",
            "full_name": "فني آخر",
            "password": "TechnicianPass123!",
        },
        headers=admin_h,
    )
    refreshed = client.get(url, headers=admin_h).json()
    assert refreshed["technician_id"] == created.json()["id"]


def test_withdraw_after_accept_and_after_start_reassigns(client, db_session):
    admin, tech1, tech2, customer = setup_basic(db_session)
    cust_h = login(client, "cust1", "customer")
    admin_h = login(client, "admin1", "admin")

    for start_first in (False, True):
        ticket = create_ticket(client, cust_h, title=f"بلاغ اعتذار {start_first}")
        first_id = ticket["technician_id"]
        first_username = "tech1" if first_id == tech1.id else "tech2"
        second_id = tech2.id if first_id == tech1.id else tech1.id
        first_h = login(client, first_username, "technician")
        url = f"/api/tickets/{ticket['id']}"

        assert client.post(f"{url}/accept", headers=first_h).status_code == 200
        client.post(
            f"{url}/arrival", json={"arrival_at": future()}, headers=first_h
        )
        if start_first:
            assert client.post(f"{url}/start", headers=first_h).status_code == 200

        withdrawn = client.post(
            f"{url}/withdraw",
            json={"reason": "ظرف عائلي طارئ"},
            headers=first_h,
        )
        assert withdrawn.status_code == 200
        body = withdrawn.json()
        assert body["status"] == "assigned"
        assert body["technician_id"] == second_id
        assert body["arrival_at"] is None
        assert body["started_at"] is None

        assignments = client.get(f"{url}/assignments", headers=admin_h).json()
        assert assignments[0]["status"] == "withdrawn"
        assert assignments[0]["response_reason"] == "ظرف عائلي طارئ"
        assert len(assignments) == 2


def test_customer_cancel_after_assignment_and_after_start(client, db_session):
    admin, tech1, tech2, customer = setup_basic(db_session)
    cust_h = login(client, "cust1", "customer")

    for start_first in (False, True):
        ticket = create_ticket(client, cust_h, title=f"بلاغ إلغاء {start_first}")
        tech_username = "tech1" if ticket["technician_id"] == tech1.id else "tech2"
        tech_h = login(client, tech_username, "technician")
        url = f"/api/tickets/{ticket['id']}"
        if start_first:
            client.post(f"{url}/accept", headers=tech_h)
            client.post(f"{url}/start", headers=tech_h)

        assert client.post(
            f"{url}/cancel", json={"reason": "  "}, headers=cust_h
        ).status_code == 422

        cancelled = client.post(
            f"{url}/cancel",
            json={"reason": "تم حل المشكلة من طرفنا"},
            headers=cust_h,
        )
        assert cancelled.status_code == 200
        assert cancelled.json()["status"] == "cancelled"
        assert cancelled.json()["cancellation_reason"] == "تم حل المشكلة من طرفنا"
        assert cancelled.json()["cancelled_at"] is not None

        # Technician was notified with the reason.
        notifications = client.get("/api/notifications", headers=tech_h).json()
        cancel_notes = [n for n in notifications if n["type"] == "ticket_cancelled"]
        assert cancel_notes
        assert "تم حل المشكلة من طرفنا" in cancel_notes[0]["message"]

        # Cancelling again is a conflict; technician actions no longer work.
        assert client.post(
            f"{url}/cancel", json={"reason": "مرة أخرى"}, headers=cust_h
        ).status_code == 409
        assert client.post(f"{url}/accept", headers=tech_h).status_code == 409


def test_completed_ticket_cannot_be_cancelled(client, db_session):
    admin, tech1, tech2, customer = setup_basic(db_session)
    cust_h = login(client, "cust1", "customer")
    ticket = create_ticket(client, cust_h)
    tech_username = "tech1" if ticket["technician_id"] == tech1.id else "tech2"
    tech_h = login(client, tech_username, "technician")
    url = f"/api/tickets/{ticket['id']}"
    client.post(f"{url}/accept", headers=tech_h)
    client.post(f"{url}/start", headers=tech_h)
    client.post(f"{url}/complete", headers=tech_h)

    response = client.post(
        f"{url}/cancel", json={"reason": "لم أعد بحاجة"}, headers=cust_h
    )
    assert response.status_code == 409
    assert "مكتمل" in response.json()["detail"]


def test_other_customer_cannot_cancel_and_technician_cannot_cancel(
    client, db_session
):
    setup_basic(db_session)
    make_customer(db_session, "cust2")
    cust_h = login(client, "cust1", "customer")
    ticket = create_ticket(client, cust_h)
    url = f"/api/tickets/{ticket['id']}"

    other_h = login(client, "cust2", "customer")
    assert client.post(
        f"{url}/cancel", json={"reason": "إلغاء"}, headers=other_h
    ).status_code == 404

    tech_h = login(client, "tech1", "technician")
    assert client.post(
        f"{url}/cancel", json={"reason": "إلغاء"}, headers=tech_h
    ).status_code == 403


def test_admin_reassign_and_admin_cancel(client, db_session):
    admin, tech1, tech2, customer = setup_basic(db_session)
    cust_h = login(client, "cust1", "customer")
    admin_h = login(client, "admin1", "admin")
    ticket = create_ticket(client, cust_h)
    first_id = ticket["technician_id"]
    second_id = tech2.id if first_id == tech1.id else tech1.id
    url = f"/api/tickets/{ticket['id']}"

    reassigned = client.post(
        f"{url}/reassign",
        json={"reason": "توزيع أفضل للأحمال"},
        headers=admin_h,
    )
    assert reassigned.status_code == 200
    assert reassigned.json()["technician_id"] == second_id

    # Customers/technicians cannot use admin assignment endpoints.
    assert client.post(f"{url}/assign", headers=cust_h).status_code == 403
    assert client.post(
        f"{url}/reassign", json={"reason": "x"}, headers=cust_h
    ).status_code == 403

    cancelled = client.post(
        f"{url}/cancel", json={"reason": "بلاغ مكرر"}, headers=admin_h
    )
    assert cancelled.json()["status"] == "cancelled"


def test_deactivating_technician_reassigns_open_tickets(client, db_session):
    admin, tech1, tech2, customer = setup_basic(db_session)
    cust_h = login(client, "cust1", "customer")
    admin_h = login(client, "admin1", "admin")
    ticket = create_ticket(client, cust_h)
    first_id = ticket["technician_id"]
    second_id = tech2.id if first_id == tech1.id else tech1.id

    response = client.patch(
        f"/api/admin/users/{first_id}/status",
        json={"is_active": False},
        headers=admin_h,
    )
    assert response.status_code == 200
    refreshed = client.get(
        f"/api/tickets/{ticket['id']}", headers=admin_h
    ).json()
    assert refreshed["status"] == "assigned"
    assert refreshed["technician_id"] == second_id

    # Reactivating makes him eligible again for new tickets.
    client.patch(
        f"/api/admin/users/{first_id}/status",
        json={"is_active": True},
        headers=admin_h,
    )
    second_ticket = create_ticket(client, cust_h, title="بلاغ بعد التفعيل")
    # tech2-equivalent now carries one open ticket, reactivated carries none.
    assert second_ticket["technician_id"] == first_id


def test_status_filter(client, db_session):
    setup_basic(db_session)
    cust_h = login(client, "cust1", "customer")
    ticket = create_ticket(client, cust_h)
    assigned = client.get(
        "/api/tickets", params={"status": "assigned"}, headers=cust_h
    ).json()
    assert [t["id"] for t in assigned] == [ticket["id"]]
    assert client.get(
        "/api/tickets", params={"status": "completed"}, headers=cust_h
    ).json() == []
