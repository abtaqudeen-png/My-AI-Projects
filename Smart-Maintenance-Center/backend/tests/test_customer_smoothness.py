"""Customer smoothness backend: profile/prefs/password, preferred
visit, duplicate check, reschedule, preventive visits, handoff,
ticket list sort/filter."""

from datetime import datetime, timedelta, timezone

from helpers import (
    PASSWORD,
    create_ticket,
    login,
    make_admin,
    make_customer,
    make_technician,
)
from app.models.audit_log import AuditLog
from app.models.human_handoff import HumanHandoffRequest
from app.models.notification import Notification
from app.models.preventive import PreventivePlan
from app.models.ticket import Ticket, TicketPriority, TicketSeverity


def _future(days=2):
    return datetime.now(timezone.utc) + timedelta(days=days)


def _notes(db, user_id, type_value=None):
    query = db.query(Notification).filter(Notification.user_id == user_id)
    rows = query.all()
    if type_value:
        rows = [r for r in rows if r.type.value == type_value]
    return rows


def _plan(db, admin, **over):
    data = dict(
        title="فحص التكييف الدوري",
        maintenance_type="التكييف",
        building_number="10",
        apartment_number="5",
        customer_id=None,
        frequency_kind="monthly",
        interval_days=30,
        next_due_at=_future(7),
        checklist="تنظيف الفلاتر وفحص التبريد",
        is_active=True,
        created_by=admin.id,
    )
    data.update(over)
    plan = PreventivePlan(**data)
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return plan


# ---------------------------------------------------------------- profile

def test_profile_phone_and_building_not_editable(client, db_session):
    make_admin(db_session)
    customer = make_customer(db_session)
    cust_h = login(client, "cust1", "customer")

    me = client.get("/api/auth/me", headers=cust_h).json()
    assert me["phone"] is None
    assert me["notify_ticket_updates"] is True
    assert me["notify_comments"] is True
    assert me["notify_preventive"] is True

    updated = client.patch(
        "/api/auth/me/profile",
        json={"full_name": "عميل محدّث", "phone": "+966 55-123 4567"},
        headers=cust_h,
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["full_name"] == "عميل محدّث"
    assert updated.json()["phone"] == "+966 55-123 4567"
    assert updated.json()["building_number"] == "10"

    # Building/apartment are admin-set: rejected, never applied.
    rejected = client.patch(
        "/api/auth/me/profile",
        json={"building_number": "99", "apartment_number": "1"},
        headers=cust_h,
    )
    assert rejected.status_code == 422
    db_session.expire_all()
    assert customer.building_number == "10"
    assert customer.apartment_number == "5"

    bad_phone = client.patch(
        "/api/auth/me/profile", json={"phone": "abc"}, headers=cust_h
    )
    assert bad_phone.status_code == 422

    cleared = client.patch(
        "/api/auth/me/profile", json={"phone": ""}, headers=cust_h
    )
    assert cleared.status_code == 200
    assert cleared.json()["phone"] is None

    actions = [a.action for a in db_session.query(AuditLog).all()]
    assert "user.profile_updated" in actions


def test_password_change_wrong_current_and_success(client, db_session):
    make_customer(db_session)
    cust_h = login(client, "cust1", "customer")

    wrong = client.post(
        "/api/auth/me/password",
        json={"current_password": "WrongPassword123!",
              "new_password": "NewPassword123!"},
        headers=cust_h,
    )
    assert wrong.status_code == 400

    short = client.post(
        "/api/auth/me/password",
        json={"current_password": PASSWORD, "new_password": "short123"},
        headers=cust_h,
    )
    assert short.status_code == 422  # existing policy: >= 12

    ok = client.post(
        "/api/auth/me/password",
        json={"current_password": PASSWORD,
              "new_password": "NewPassword123!"},
        headers=cust_h,
    )
    assert ok.status_code == 200, ok.text
    assert ok.json()["message"]

    old_login = client.post(
        "/api/auth/login",
        json={"username": "cust1", "password": PASSWORD,
              "role": "customer"},
    )
    assert old_login.status_code == 401
    login(client, "cust1", "customer", password="NewPassword123!")

    audit = (
        db_session.query(AuditLog)
        .filter(AuditLog.action == "user.password_changed")
        .one()
    )
    assert audit.before is None and audit.after is None


def test_notification_preferences_suppress_noncritical_not_critical(
    client, db_session
):
    admin = make_admin(db_session)
    tech = make_technician(db_session)
    customer = make_customer(db_session)
    cust_h = login(client, "cust1", "customer")
    tech_h = login(client, "tech1", "technician")
    admin_h = login(client, "admin1", "admin")

    prefs = client.patch(
        "/api/auth/me/notification-preferences",
        json={"notify_comments": False, "notify_ticket_updates": False,
              "notify_preventive": False},
        headers=cust_h,
    )
    assert prefs.status_code == 200, prefs.text
    assert prefs.json()["notify_comments"] is False

    ticket = create_ticket(client, cust_h)
    # ticket_updates suppressed for the customer, not for tech/admin.
    assert _notes(db_session, customer.id, "ticket_assigned") == []
    assert _notes(db_session, tech.id, "ticket_assigned")
    assert _notes(db_session, admin.id, "ticket_created")

    comment = client.post(
        f"/api/tickets/{ticket['id']}/comments",
        json={"body": "سأصل غدًا صباحًا", "visibility": "shared"},
        headers=tech_h,
    )
    assert comment.status_code == 201, comment.text
    assert _notes(db_session, customer.id, "ticket_comment") == []
    # Admin still gets the comment notification.
    assert _notes(db_session, admin.id, "ticket_comment")

    # Critical/safety always delivered despite preferences.
    critical = create_ticket(
        client, cust_h,
        description="يوجد تسرب غاز قوي في المطبخ ورائحة غاز واضحة",
    )
    assert critical["severity"] == "critical"
    assert _notes(db_session, customer.id, "emergency_escalated")
    assert _notes(db_session, admin.id, "emergency_escalated")

    # Preventive generation notice suppressed by notify_preventive.
    plan = _plan(
        db_session, admin, customer_id=customer.id,
        next_due_at=datetime.now(timezone.utc) - timedelta(hours=1),
    )
    generated = client.post(
        f"/api/admin/preventive-plans/{plan.id}/generate", headers=admin_h
    )
    assert generated.status_code == 200, generated.text
    assert _notes(db_session, customer.id, "preventive_visit") == []
    assert _notes(db_session, admin.id, "ticket_created")


# ------------------------------------------------------- preferred visit

def test_preferred_visit_create_and_past_rejected(client, db_session):
    make_admin(db_session)
    make_technician(db_session)
    make_customer(db_session)
    cust_h = login(client, "cust1", "customer")

    when = _future(3)
    ticket = create_ticket(
        client, cust_h,
        preferred_visit_at=when.isoformat(),
        preferred_visit_note="بعد الظهر أفضل",
    )
    assert ticket["preferred_visit_note"] == "بعد الظهر أفضل"
    assert ticket["preferred_visit_at"].startswith(
        when.strftime("%Y-%m-%dT%H:%M")
    )
    fetched = client.get(f"/api/tickets/{ticket['id']}", headers=cust_h)
    assert fetched.json()["preferred_visit_note"] == "بعد الظهر أفضل"

    past = client.post(
        "/api/tickets",
        json={
            "description": "يوجد تسرب مياه أسفل المغسلة في الحمام",
            "confirmed": True,
            "preferred_visit_at": _future(-2).isoformat(),
        },
        headers=cust_h,
    )
    assert past.status_code == 400
    assert "المستقبل" in past.json()["detail"]


def test_duplicate_check_flags_own_open_ticket_only(client, db_session):
    make_admin(db_session)
    make_technician(db_session)
    make_customer(db_session)
    make_customer(db_session, "cust2", building_number="10",
                  apartment_number="6")
    cust_h = login(client, "cust1", "customer")
    cust2_h = login(client, "cust2", "customer")

    ticket = create_ticket(
        client, cust_h,
        description="يوجد تسرب مياه واضح أسفل مغسلة الحمام ويزداد "
                    "عند فتح الصنبور منذ الصباح",
    )
    check = client.post(
        "/api/tickets/duplicate-check",
        json={
            "description": "تسرب مياه أسفل مغسلة الحمام يزداد عند "
                           "فتح الصنبور",
            "maintenance_type": "السباكة",
        },
        headers=cust_h,
    )
    assert check.status_code == 200, check.text
    duplicates = check.json()["duplicates"]
    assert [d["id"] for d in duplicates] == [ticket["id"]]
    assert duplicates[0]["similarity"] >= 0.25
    assert duplicates[0]["status"] == ticket["status"]

    unrelated = client.post(
        "/api/tickets/duplicate-check",
        json={"description": "باب الخزانة الخشبي مكسور ويحتاج نجارة"},
        headers=cust_h,
    )
    assert unrelated.json()["duplicates"] == []

    # Another customer never sees cust1's ticket as a duplicate.
    other = client.post(
        "/api/tickets/duplicate-check",
        json={
            "description": "تسرب مياه أسفل مغسلة الحمام يزداد عند "
                           "فتح الصنبور",
            "maintenance_type": "السباكة",
        },
        headers=cust2_h,
    )
    assert other.json()["duplicates"] == []
    # No side effects.
    assert db_session.query(Ticket).count() == 1


def test_reschedule_request_comment_notification_and_isolation(
    client, db_session
):
    admin = make_admin(db_session)
    tech = make_technician(db_session)
    make_customer(db_session)
    make_customer(db_session, "cust2", building_number="10",
                  apartment_number="6")
    cust_h = login(client, "cust1", "customer")
    cust2_h = login(client, "cust2", "customer")
    tech_h = login(client, "tech1", "technician")

    ticket = create_ticket(client, cust_h)
    assert ticket["technician_id"] == tech.id
    when = _future(4)
    response = client.post(
        f"/api/tickets/{ticket['id']}/reschedule-request",
        json={"preferred_visit_at": when.isoformat(),
              "note": "مساءً إن أمكن"},
        headers=cust_h,
    )
    assert response.status_code == 200, response.text
    assert response.json()["preferred_visit_note"] == "مساءً إن أمكن"
    assert response.json()["status"] == ticket["status"]

    comments = client.get(
        f"/api/tickets/{ticket['id']}/comments", headers=tech_h
    ).json()
    assert any(
        "طلب إعادة جدولة الزيارة" in c["body"]
        and "مساءً إن أمكن" in c["body"]
        for c in comments
    )
    assert _notes(db_session, admin.id, "reschedule_request")
    assert _notes(db_session, tech.id, "reschedule_request")
    history = client.get(
        f"/api/tickets/{ticket['id']}/history", headers=cust_h
    ).json()
    assert any(h["event_type"] == "reschedule_requested" for h in history)
    actions = [a.action for a in db_session.query(AuditLog).all()]
    assert "ticket.reschedule_requested" in actions

    # Other customer: 404, and past time: 400.
    assert client.post(
        f"/api/tickets/{ticket['id']}/reschedule-request",
        json={"preferred_visit_at": when.isoformat()}, headers=cust2_h,
    ).status_code == 404
    assert client.post(
        f"/api/tickets/{ticket['id']}/reschedule-request",
        json={"preferred_visit_at": _future(-1).isoformat()},
        headers=cust_h,
    ).status_code == 400


# ------------------------------------------------------------- preventive

def test_preventive_visits_confirm_reschedule_ics_isolation(
    client, db_session
):
    admin = make_admin(db_session)
    tech = make_technician(db_session)
    customer = make_customer(db_session)
    make_customer(db_session, "cust2", building_number="10",
                  apartment_number="6")
    cust_h = login(client, "cust1", "customer")
    cust2_h = login(client, "cust2", "customer")

    linked = _plan(db_session, admin, customer_id=customer.id,
                   preferred_technician_id=tech.id)
    unit_match = _plan(db_session, admin, title="فحص السباكة الدوري",
                       maintenance_type="السباكة")
    building_wide = _plan(db_session, admin, title="فحص المصعد",
                          maintenance_type="المصاعد",
                          apartment_number=None)
    other_unit = _plan(db_session, admin, title="زيارة وحدة أخرى",
                       apartment_number="9")

    visits = client.get(
        "/api/customer/preventive-visits", headers=cust_h
    ).json()["visits"]
    ids = {v["plan_id"] for v in visits}
    assert ids == {linked.id, unit_match.id}
    visit = next(v for v in visits if v["plan_id"] == linked.id)
    assert visit["title"] == linked.title
    assert visit["type"] == "التكييف"
    assert visit["building"] == "10"
    assert visit["apartment"] == "5"
    assert visit["technician_name"] == tech.full_name
    assert visit["checklist"]
    assert visit["next_due_at"]
    assert visit["occurrence_status"] == "scheduled"
    assert visit["customer_confirmed_at"] is None

    # Isolation: other customer and building-wide plan.
    assert client.post(
        f"/api/customer/preventive-visits/{linked.id}/confirm",
        headers=cust2_h,
    ).status_code == 404
    assert client.get(
        f"/api/customer/preventive-visits/{building_wide.id}/calendar.ics",
        headers=cust_h,
    ).status_code == 404
    assert client.get(
        f"/api/customer/preventive-visits/{other_unit.id}/calendar.ics",
        headers=cust_h,
    ).status_code == 404

    confirmed = client.post(
        f"/api/customer/preventive-visits/{linked.id}/confirm",
        headers=cust_h,
    )
    assert confirmed.status_code == 200, confirmed.text
    assert confirmed.json()["customer_confirmed_at"]
    assert _notes(db_session, admin.id, "preventive_visit")
    # Idempotent: no second admin notification.
    before = len(_notes(db_session, admin.id, "preventive_visit"))
    again = client.post(
        f"/api/customer/preventive-visits/{linked.id}/confirm",
        headers=cust_h,
    )
    assert again.json()["customer_confirmed_at"] == \
        confirmed.json()["customer_confirmed_at"]
    assert len(_notes(db_session, admin.id, "preventive_visit")) == before

    due_before = linked.next_due_at
    preferred = _future(10)
    rescheduled = client.post(
        f"/api/customer/preventive-visits/{linked.id}/reschedule-request",
        json={"preferred_at": preferred.isoformat(),
              "note": "أكون مسافرًا"},
        headers=cust_h,
    )
    assert rescheduled.status_code == 200, rescheduled.text
    body = rescheduled.json()
    assert body["customer_reschedule_note"] == "أكون مسافرًا"
    assert body["customer_reschedule_preferred_at"]
    assert body["customer_confirmed_at"] is None
    db_session.expire_all()
    # Admin decides: the plan due date did not silently move.
    assert linked.next_due_at == due_before

    ics = client.get(
        f"/api/customer/preventive-visits/{linked.id}/calendar.ics",
        headers=cust_h,
    )
    assert ics.status_code == 200
    assert ics.headers["content-type"].startswith("text/calendar")
    assert "attachment" in ics.headers["content-disposition"]
    text = ics.text
    assert "BEGIN:VCALENDAR" in text and "BEGIN:VEVENT" in text
    assert f"UID:preventive-plan-{linked.id}-" in text
    assert "DTSTART:" in text
    assert "SUMMARY:" in text

    actions = [a.action for a in db_session.query(AuditLog).all()]
    assert "preventive_visit_confirmed" in actions
    assert "preventive_visit_reschedule_requested" in actions


# ---------------------------------------------------------------- handoff

def test_handoff_dedupe_and_isolation(client, db_session):
    admin = make_admin(db_session)
    make_technician(db_session)
    customer = make_customer(db_session)
    make_customer(db_session, "cust2", building_number="10",
                  apartment_number="6")
    cust_h = login(client, "cust1", "customer")
    cust2_h = login(client, "cust2", "customer")
    tech_h = login(client, "tech1", "technician")
    ticket = create_ticket(client, cust_h)

    first = client.post(
        "/api/ai/handoff",
        json={"message": "أريد التحدث مع موظف", "ticket_id": ticket["id"]},
        headers=cust_h,
    )
    assert first.status_code == 200, first.text
    assert "تم إرسال طلبك للإدارة" in first.json()["message"]
    assert first.json()["deduplicated"] is False
    assert _notes(db_session, admin.id, "human_handoff")

    second = client.post(
        "/api/ai/handoff",
        json={"message": "مرة أخرى"}, headers=cust_h,
    )
    assert second.status_code == 200
    assert second.json()["id"] == first.json()["id"]
    assert second.json()["deduplicated"] is True
    assert db_session.query(HumanHandoffRequest).count() == 1
    assert len(_notes(db_session, admin.id, "human_handoff")) == 1

    # Another customer's ticket cannot be linked; tech cannot handoff.
    assert client.post(
        "/api/ai/handoff", json={"ticket_id": ticket["id"]},
        headers=cust2_h,
    ).status_code == 404
    assert client.post(
        "/api/ai/handoff", json={}, headers=tech_h
    ).status_code == 403
    actions = [a.action for a in db_session.query(AuditLog).all()]
    assert "human_handoff_requested" in actions
    assert customer.id  # silence unused


# ------------------------------------------------------------- list sort

def test_ticket_list_sort_priority_and_filters(client, db_session):
    make_admin(db_session)
    make_technician(db_session)
    customer = make_customer(db_session)
    cust_h = login(client, "cust1", "customer")

    low = create_ticket(
        client, cust_h,
        description="باب الخزانة الخشبي يحتاج إصلاح نجارة بسيط",
    )
    normal = create_ticket(client, cust_h)
    # Force distinct priorities directly for a deterministic order.
    db_session.query(Ticket).filter(Ticket.id == low["id"]).update(
        {Ticket.priority: TicketPriority.LOW,
         Ticket.severity: TicketSeverity.LOW}
    )
    db_session.query(Ticket).filter(Ticket.id == normal["id"]).update(
        {Ticket.priority: TicketPriority.URGENT,
         Ticket.severity: TicketSeverity.HIGH}
    )
    db_session.commit()

    by_priority = client.get(
        "/api/tickets", params={"sort": "priority"}, headers=cust_h
    ).json()
    assert [t["id"] for t in by_priority] == [normal["id"], low["id"]]

    by_newest = client.get(
        "/api/tickets", params={"sort": "newest"}, headers=cust_h
    ).json()
    assert [t["id"] for t in by_newest] == [normal["id"], low["id"]]

    plumbing = client.get(
        "/api/tickets",
        params={"maintenance_type": "السباكة"}, headers=cust_h,
    ).json()
    assert [t["id"] for t in plumbing] == [normal["id"]]

    now = datetime.now(timezone.utc)
    in_range = client.get(
        "/api/tickets",
        params={
            "date_from": (now - timedelta(days=1)).isoformat(),
            "date_to": (now + timedelta(days=1)).isoformat(),
        },
        headers=cust_h,
    ).json()
    assert {t["id"] for t in in_range} == {low["id"], normal["id"]}
    out_range = client.get(
        "/api/tickets",
        params={"date_to": (now - timedelta(days=1)).isoformat()},
        headers=cust_h,
    ).json()
    assert out_range == []
    assert customer.id
