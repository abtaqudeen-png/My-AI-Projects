from helpers import (
    PASSWORD,
    create_ticket,
    login,
    make_admin,
    make_customer,
    make_technician,
)


def test_admin_stats_and_assignment_log(client, db_session):
    make_admin(db_session)
    tech1 = make_technician(db_session, "tech1")
    tech2 = make_technician(db_session, "tech2")
    make_customer(db_session, "cust1")
    make_customer(db_session, "cust2")
    cust_h = login(client, "cust1", "customer")
    admin_h = login(client, "admin1", "admin")

    first = create_ticket(client, cust_h, title="البلاغ الأول")
    second = create_ticket(client, cust_h, title="البلاغ الثاني")
    # Fair assignment: the two tickets go to different technicians.
    assert first["technician_id"] != second["technician_id"]

    first_username = "tech1" if first["technician_id"] == tech1.id else "tech2"
    first_h = login(client, first_username, "technician")
    client.post(
        f"/api/tickets/{first['id']}/reject",
        json={"reason": "لا أستطيع الحضور"},
        headers=first_h,
    )

    stats = client.get("/api/admin/stats", headers=admin_h)
    assert stats.status_code == 200
    body = stats.json()
    assert body["total_users"] == 5
    assert body["admins"] == 1
    assert body["technicians"] == 2
    assert body["active_technicians"] == 2
    assert body["customers"] == 2
    assert body["total_tickets"] == 2
    assert body["tickets_by_status"]["assigned"] == 2
    assert body["waiting_assignment"] == 0
    assert body["open_tickets"] == 2
    assert body["total_assignments"] == 3
    assert body["assignments_by_status"]["rejected"] == 1
    assert body["assignments_by_status"]["pending"] == 2
    workloads = {w["technician_id"]: w for w in body["technician_workloads"]}
    assert workloads[first["technician_id"]]["rejected_assignments"] == 1
    assert sum(w["open_tickets"] for w in workloads.values()) == 2

    log = client.get("/api/admin/assignments", headers=admin_h).json()
    assert len(log) == 3
    assert all(item["ticket_title"] for item in log)
    assert all(item["technician_name"] for item in log)

    rejected = client.get(
        "/api/admin/assignments",
        params={"status": "rejected"},
        headers=admin_h,
    ).json()
    assert len(rejected) == 1
    assert rejected[0]["response_reason"] == "لا أستطيع الحضور"

    by_technician = client.get(
        "/api/admin/assignments",
        params={"technician_id": first["technician_id"]},
        headers=admin_h,
    ).json()
    assert by_technician
    assert all(
        item["technician_id"] == first["technician_id"]
        for item in by_technician
    )


def test_admin_endpoints_forbidden_for_other_roles(client, db_session):
    make_admin(db_session)
    make_technician(db_session, "tech1")
    make_customer(db_session, "cust1")
    for username, role in [("tech1", "technician"), ("cust1", "customer")]:
        headers = login(client, username, role)
        assert client.get("/api/admin/stats", headers=headers).status_code == 403
        assert client.get(
            "/api/admin/assignments", headers=headers
        ).status_code == 403
        assert client.get("/api/admin/users", headers=headers).status_code == 403
    assert client.get("/api/admin/stats").status_code == 401


def test_admin_get_user_and_password_reset_then_login(client, db_session):
    make_admin(db_session)
    customer = make_customer(db_session, "cust1")
    admin_h = login(client, "admin1", "admin")

    fetched = client.get(f"/api/admin/users/{customer.id}", headers=admin_h)
    assert fetched.status_code == 200
    assert fetched.json()["username"] == "cust1"
    assert "hashed_password" not in fetched.json()
    assert client.get("/api/admin/users/99999", headers=admin_h).status_code == 404

    reset = client.patch(
        f"/api/admin/users/{customer.id}/password",
        json={"new_password": "BrandNewPassword123!"},
        headers=admin_h,
    )
    assert reset.status_code == 200
    assert client.post(
        "/api/auth/login",
        json={"username": "cust1", "password": PASSWORD, "role": "customer"},
    ).status_code == 401
    assert client.post(
        "/api/auth/login",
        json={
            "username": "cust1",
            "password": "BrandNewPassword123!",
            "role": "customer",
        },
    ).status_code == 200
