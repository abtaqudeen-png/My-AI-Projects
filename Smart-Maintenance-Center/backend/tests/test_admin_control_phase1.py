"""Phase 1: SLA/escalation, admin classification edit with safety
floor, audit log, advanced filters/export, bulk actions."""

from datetime import datetime, timedelta, timezone

from helpers import (
    create_ticket,
    login,
    make_admin,
    make_customer,
    make_technician,
)

from app.models.audit_log import AuditLog
from app.models.notification import Notification, NotificationType
from app.models.ticket import Ticket, TicketPriority, TicketSeverity


def setup_basic(db):
    admin = make_admin(db)
    tech = make_technician(db)
    customer = make_customer(db)
    return admin, tech, customer


def headers(client):
    return (
        login(client, "admin1", role="admin"),
        login(client, "tech1", role="technician"),
        login(client, "cust1", role="customer"),
    )


def backdate(db, ticket_id, *, hours):
    ticket = db.get(Ticket, ticket_id)
    past = datetime.now(timezone.utc) - timedelta(hours=hours)
    ticket.created_at = past
    # Deadlines were computed at creation; shift them with the ticket.
    from app.services import sla_service

    sla_service.apply_sla_deadlines(ticket, past)
    db.commit()
    return ticket


def test_sla_deadlines_set_from_priority(client, db_session):
    setup_basic(db_session)
    _, _, cust = headers(client)
    ticket = create_ticket(client, cust)  # plumbing medium/normal
    assert ticket["response_due_at"] is not None
    assert ticket["resolution_due_at"] is not None
    assert ticket["severity_floor"] == "medium"
    assert ticket["classification_source"] == "system_rules"
    assert ticket["sla_state"] == "on_track"
    assert ticket["is_overdue"] is False
    created = datetime.fromisoformat(ticket["created_at"])
    response_due = datetime.fromisoformat(ticket["response_due_at"])
    resolution_due = datetime.fromisoformat(ticket["resolution_due_at"])
    assert response_due - created == timedelta(hours=4)
    assert resolution_due - created == timedelta(hours=72)


def test_escalation_notifies_admins_once_per_level(client, db_session):
    setup_basic(db_session)
    admin_h, _, cust = headers(client)
    ticket = create_ticket(client, cust)
    # 5h old, not accepted: response SLA (4h) breached, level 1.
    backdate(db_session, ticket["id"], hours=5)
    first = client.post("/api/admin/sla/check", headers=admin_h)
    assert first.status_code == 200, first.text
    assert first.json()["escalated"] == 1
    second = client.post("/api/admin/sla/check", headers=admin_h)
    assert second.json()["escalated"] == 0  # dedup: no spam
    notes = (
        db_session.query(Notification)
        .filter(Notification.type == NotificationType.SLA_ESCALATED)
        .all()
    )
    assert len(notes) == 1
    # Age past resolution (72h): escalates to level 2, one more notice.
    backdate(db_session, ticket["id"], hours=80)
    third = client.post("/api/admin/sla/check", headers=admin_h)
    assert third.json()["escalated"] == 1
    notes = (
        db_session.query(Notification)
        .filter(Notification.type == NotificationType.SLA_ESCALATED)
        .all()
    )
    assert len(notes) == 2
    alerts = client.get("/api/admin/alerts", headers=admin_h).json()
    assert alerts["overdue"] == 1
    assert alerts["resolution_overdue"] == 1
    assert alerts["queue"][0]["id"] == ticket["id"]
    assert alerts["queue"][0]["sla_state"] == "resolution_overdue"


def test_admin_edit_raise_then_lower_to_floor(client, db_session):
    setup_basic(db_session)
    admin_h, _, cust = headers(client)
    ticket = create_ticket(client, cust)  # medium floor
    raised = client.patch(
        f"/api/admin/tickets/{ticket['id']}/classification",
        json={"severity": "high", "reason": "تسرب أكبر مما بدا"},
        headers=admin_h,
    )
    assert raised.status_code == 200, raised.text
    body = raised.json()
    assert body["severity"] == "high"
    assert body["priority"] == "high"  # mapped from severity
    assert body["classification_source"] == "admin"
    lowered = client.patch(
        f"/api/admin/tickets/{ticket['id']}/classification",
        json={"severity": "medium", "reason": "تبين أنه محدود"},
        headers=admin_h,
    )
    assert lowered.status_code == 200, lowered.text
    assert lowered.json()["severity"] == "medium"


def test_admin_edit_below_safety_floor_forbidden(client, db_session):
    setup_basic(db_session)
    admin_h, _, cust = headers(client)
    critical = create_ticket(
        client, cust,
        description="يوجد تسرب غاز قوي في المطبخ ورائحة غاز واضحة",
    )
    assert critical["severity"] == "critical"
    response = client.patch(
        f"/api/admin/tickets/{critical['id']}/classification",
        json={"severity": "low", "reason": "محاولة تخفيض"},
        headers=admin_h,
    )
    assert response.status_code == 422
    assert "قواعد السلامة" in response.json()["detail"]
    # Priority cannot drop below the floor mapping either.
    response = client.patch(
        f"/api/admin/tickets/{critical['id']}/classification",
        json={"priority": "low", "reason": "محاولة تخفيض"},
        headers=admin_h,
    )
    assert response.status_code == 422
    # Type must come from the closed taxonomy.
    response = client.patch(
        f"/api/admin/tickets/{critical['id']}/classification",
        json={"maintenance_type": "حدادة", "reason": "نوع غير معتمد"},
        headers=admin_h,
    )
    assert response.status_code == 422
    # Reason is mandatory.
    response = client.patch(
        f"/api/admin/tickets/{critical['id']}/classification",
        json={"severity": "critical"},
        headers=admin_h,
    )
    assert response.status_code == 422


def test_audit_log_records_and_is_admin_only(client, db_session):
    setup_basic(db_session)
    admin_h, tech_h, cust = headers(client)
    ticket = create_ticket(client, cust)
    client.patch(
        f"/api/admin/tickets/{ticket['id']}/classification",
        json={"severity": "high", "reason": "رفع الخطورة"},
        headers=admin_h,
    )
    # User creation + password reset are audited without secrets.
    created = client.post(
        "/api/admin/users/technicians",
        json={"username": "tech2", "full_name": "فني ثان",
              "password": "long-password-123"},
        headers=admin_h,
    )
    assert created.status_code == 201, created.text
    user_id = created.json()["id"]
    reset = client.patch(
        f"/api/admin/users/{user_id}/password",
        json={"new_password": "another-long-password-456"},
        headers=admin_h,
    )
    assert reset.status_code == 200, reset.text

    entries = client.get("/api/admin/audit-log", headers=admin_h).json()
    actions = [e["action"] for e in entries]
    assert "ticket.classification_updated" in actions
    assert "user.created" in actions
    assert "user.password_reset" in actions
    blob = str(entries)
    assert "long-password-123" not in blob
    assert "another-long-password-456" not in blob
    edit = next(
        e for e in entries if e["action"] == "ticket.classification_updated"
    )
    assert edit["actor_name"] == "المدير"
    assert edit["reason"] == "رفع الخطورة"
    assert '"medium"' in edit["before"] and '"high"' in edit["after"]
    # Filters work.
    filtered = client.get(
        "/api/admin/audit-log",
        params={"entity_type": "ticket", "entity_id": ticket["id"]},
        headers=admin_h,
    ).json()
    assert filtered and all(e["entity_id"] == ticket["id"] for e in filtered)
    # Non-admins are rejected.
    assert client.get("/api/admin/audit-log", headers=cust).status_code == 403
    assert client.get("/api/admin/audit-log", headers=tech_h).status_code == 403
    assert client.get("/api/admin/alerts", headers=cust).status_code == 403


def test_advanced_filters_and_export(client, db_session):
    setup_basic(db_session)
    admin_h, _, cust = headers(client)
    plumbing = create_ticket(client, cust)
    electrical = create_ticket(
        client, cust,
        description="انقطاع الكهرباء عن الشقة بالكامل منذ الصباح",
    )
    backdate(db_session, plumbing["id"], hours=100)  # overdue

    by_type = client.get(
        "/api/tickets", params={"maintenance_type": "الكهرباء"},
        headers=admin_h,
    ).json()
    assert [t["id"] for t in by_type] == [electrical["id"]]
    overdue = client.get(
        "/api/tickets", params={"overdue_only": True}, headers=admin_h
    ).json()
    assert [t["id"] for t in overdue] == [plumbing["id"]]
    urgent_first = client.get(
        "/api/tickets", params={"sort": "urgency"}, headers=admin_h
    ).json()
    assert urgent_first[0]["id"] == electrical["id"]  # high before medium

    export = client.get(
        "/api/admin/tickets/export.csv",
        params={"maintenance_type": "الكهرباء"},
        headers=admin_h,
    )
    assert export.status_code == 200
    assert export.content.startswith(b"\xef\xbb\xbf")  # UTF-8 BOM
    text = export.content.decode("utf-8-sig")
    assert "رقم البلاغ" in text
    assert str(electrical["id"]) in text
    assert "الكهرباء" in text
    # Customer cannot export or see other tickets through filters.
    assert client.get(
        "/api/admin/tickets/export.csv", headers=cust
    ).status_code == 403
    own = client.get(
        "/api/tickets", params={"search": "الكهرباء"}, headers=cust
    ).json()
    assert [t["id"] for t in own] == [electrical["id"]]


def test_bulk_assign_and_priority_partial_failure(client, db_session):
    admin = make_admin(db_session)
    customer = make_customer(db_session)
    admin_h = login(client, "admin1", role="admin")
    cust = login(client, "cust1", role="customer")
    # No technician yet: both tickets wait.
    first = create_ticket(client, cust)
    second = create_ticket(
        client, cust, description="المكيف لا يبرد والهواء ساخن منذ أمس"
    )
    assert first["status"] == "new" and second["status"] == "new"
    # Bulk priority: one real id + one missing id -> partial failure.
    result = client.post(
        "/api/admin/tickets/bulk-priority",
        json={"ticket_ids": [first["id"], 99999], "priority": "high",
              "reason": "أولوية تشغيلية"},
        headers=admin_h,
    )
    assert result.status_code == 200, result.text
    body = result.json()
    assert body["succeeded"] == 1 and body["failed"] == 1
    assert db_session.get(Ticket, first["id"]).priority == TicketPriority.HIGH
    # Bulk assign after a technician appears (creation auto-assigns
    # waiting tickets, so cancel one path: assign remaining manually).
    make_technician(db_session)
    db_session.expire_all()
    waiting = [
        t.id for t in db_session.query(Ticket)
        .filter(Ticket.status == "new").all()
    ]
    result = client.post(
        "/api/admin/tickets/bulk-assign",
        json={"ticket_ids": waiting + [99999]},
        headers=admin_h,
    )
    body = result.json()
    assert body["failed"] == 1
    assert body["succeeded"] == len(waiting)
    # Every bulk change is audited per ticket.
    audits = (
        db_session.query(AuditLog)
        .filter(AuditLog.action == "ticket.bulk_priority_updated")
        .all()
    )
    assert len(audits) == 1 and audits[0].entity_id == first["id"]
    # Bulk priority respects the safety floor.
    critical = create_ticket(
        client, cust, description="حريق مشتعل في المطبخ ولهب واضح"
    )
    result = client.post(
        "/api/admin/tickets/bulk-priority",
        json={"ticket_ids": [critical["id"]], "priority": "low",
              "reason": "محاولة تخفيض جماعي"},
        headers=admin_h,
    ).json()
    assert result["failed"] == 1 and result["succeeded"] == 0
    assert (
        db_session.get(Ticket, critical["id"]).severity
        == TicketSeverity.CRITICAL
    )
    _ = (admin, customer)
