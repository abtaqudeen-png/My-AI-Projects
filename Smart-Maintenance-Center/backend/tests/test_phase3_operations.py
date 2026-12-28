"""Phase 3: technician profile, matching ladder, manual override,
buildings board, performance reports, technician schedule."""

import json
from datetime import datetime, timedelta, timezone

from app.models.ticket import (
    Ticket,
    TicketPriority,
    TicketSeverity,
    TicketStatus,
)
from app.models.user import TechnicianAvailability, UserRole
from app.services import technician_profile
from app.services.assignment_service import choose_technician
from tests.helpers import (
    create_ticket,
    login,
    make_admin,
    make_customer,
    make_technician,
)


def _profile(db, tech, **fields):
    for key, value in fields.items():
        if key in ("specialties", "zones", "work_days"):
            value = json.dumps(value, ensure_ascii=False)
        setattr(tech, key, value)
    db.commit()
    db.refresh(tech)
    return tech


def _ticket(db, customer, *, type_="السباكة", building="10",
            apartment="5",
            priority=TicketPriority.NORMAL, status=TicketStatus.NEW,
            severity=TicketSeverity.MEDIUM, **kw):
    ticket = Ticket(
        title="بلاغ", description="وصف", maintenance_type=type_,
        building_number=building, apartment_number=apartment,
        severity=severity, priority=priority, status=status,
        customer_id=customer.id, **kw,
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket


# --- schedule / timezone ----------------------------------------------------

def test_schedule_timezone_and_overnight(db_session):
    tech = make_technician(db_session)
    # Sunday only, 08:00-16:00 Asia/Riyadh (UTC+3).
    _profile(db_session, tech, work_days=[6],
             work_start="08:00", work_end="16:00")
    sunday_10_riyadh = datetime(2026, 12, 27, 7, 0, tzinfo=timezone.utc)
    assert sunday_10_riyadh.weekday() == 6
    assert technician_profile.within_schedule(tech, sunday_10_riyadh)
    sunday_20_riyadh = datetime(2026, 12, 27, 17, 0, tzinfo=timezone.utc)
    assert not technician_profile.within_schedule(tech, sunday_20_riyadh)
    monday_10_riyadh = datetime(2026, 12, 28, 7, 0, tzinfo=timezone.utc)
    assert not technician_profile.within_schedule(tech, monday_10_riyadh)
    # Overnight shift 22:00-06:00 starting Sunday covers Monday 02:00.
    _profile(db_session, tech, work_start="22:00", work_end="06:00")
    monday_02_riyadh = datetime(2026, 12, 27, 23, 0, tzinfo=timezone.utc)
    assert technician_profile.within_schedule(tech, monday_02_riyadh)
    monday_12_riyadh = datetime(2026, 12, 28, 9, 0, tzinfo=timezone.utc)
    assert not technician_profile.within_schedule(tech, monday_12_riyadh)


# --- matching ladder --------------------------------------------------------

def test_matching_prefers_specialist_then_zone(db_session):
    customer = make_customer(db_session)
    generalist = make_technician(db_session, "gen")
    specialist_far = _profile(
        db_session, make_technician(db_session, "specfar"),
        specialties=["السباكة"], zones=["99"],
    )
    specialist_near = _profile(
        db_session, make_technician(db_session, "specnear"),
        specialties=["السباكة"], zones=["10"],
    )
    ticket = _ticket(db_session, customer)
    chosen, reason = choose_technician(db_session, set(), ticket=ticket)
    assert reason is None
    assert chosen.id == specialist_near.id
    # Without the near specialist, generalist (clean) beats far specialist
    # for a normal ticket because far fails the zone clean-match.
    chosen, _ = choose_technician(
        db_session, {specialist_near.id}, ticket=ticket
    )
    assert chosen.id == generalist.id
    assert specialist_far.id != chosen.id


def test_normal_ticket_waits_with_reason_urgent_falls_back(db_session):
    customer = make_customer(db_session)
    _profile(
        db_session, make_technician(db_session, "elec"),
        specialties=["الكهرباء"], zones=["10"],
    )
    normal = _ticket(db_session, customer)
    chosen, reason = choose_technician(db_session, set(), ticket=normal)
    assert chosen is None
    assert "السباكة" in reason and "بانتظار الإسناد" in reason
    urgent = _ticket(
        db_session, customer, priority=TicketPriority.URGENT,
        severity=TicketSeverity.HIGH,
    )
    chosen, reason = choose_technician(db_session, set(), ticket=urgent)
    assert chosen is not None and reason is None


def test_leave_cap_and_busy_ranking(db_session):
    customer = make_customer(db_session)
    on_leave = _profile(
        db_session, make_technician(db_session, "leave"),
        availability=TechnicianAvailability.ON_LEAVE,
    )
    capped = _profile(
        db_session, make_technician(db_session, "capped"),
        max_open_tickets=1,
    )
    _ticket(db_session, customer, status=TicketStatus.ASSIGNED,
            technician_id=capped.id)
    busy = _profile(
        db_session, make_technician(db_session, "busy"),
        availability=TechnicianAvailability.BUSY,
    )
    free = make_technician(db_session, "free")
    ticket = _ticket(db_session, customer)
    chosen, _ = choose_technician(db_session, set(), ticket=ticket)
    assert chosen.id == free.id
    chosen, _ = choose_technician(db_session, {free.id}, ticket=ticket)
    assert chosen.id == busy.id
    chosen, reason = choose_technician(
        db_session, {free.id, busy.id}, ticket=ticket
    )
    assert chosen is None
    assert "إجازة" in reason or "الحد الأقصى" in reason
    assert on_leave.id != (chosen.id if chosen else None)


def test_waiting_reason_persisted_on_create(client, db_session):
    make_admin(db_session)
    customer = make_customer(db_session)
    _profile(
        db_session, make_technician(db_session, "eleconly"),
        specialties=["الكهرباء"],
    )
    headers = login(client, customer.username, "customer")
    created = create_ticket(client, headers)  # plumbing, normal
    assert created["status"] == "new"
    assert created["technician_id"] is None
    assert "السباكة" in created["waiting_reason"]


# --- profile API + availability ----------------------------------------------

def test_admin_profile_update_validation_and_audit(client, db_session):
    admin = make_admin(db_session)
    tech = make_technician(db_session)
    headers = login(client, admin.username, "admin")
    bad = client.patch(
        f"/api/admin/users/{tech.id}/technician-profile",
        json={"specialties": ["سباكة غير معتمدة"]}, headers=headers,
    )
    assert bad.status_code == 422
    ok = client.patch(
        f"/api/admin/users/{tech.id}/technician-profile",
        json={
            "specialties": ["السباكة", "الكهرباء"],
            "zones": ["10", "11"],
            "work_days": [6, 0, 1, 2, 3],
            "work_start": "08:00", "work_end": "16:00",
            "availability": "busy", "max_open_tickets": 5,
        },
        headers=headers,
    )
    assert ok.status_code == 200, ok.text
    body = ok.json()
    assert body["specialties"] == ["السباكة", "الكهرباء"]
    assert body["zones"] == ["10", "11"]
    assert body["availability"] == "busy"
    assert body["max_open_tickets"] == 5
    audit = client.get(
        "/api/admin/audit-log?action=technician.profile_updated",
        headers=headers,
    )
    assert audit.status_code == 200
    assert any(e["entity_id"] == tech.id for e in audit.json())
    # Customer cannot touch profiles.
    customer = make_customer(db_session)
    cust_headers = login(client, customer.username, "customer")
    denied = client.patch(
        f"/api/admin/users/{tech.id}/technician-profile",
        json={}, headers=cust_headers,
    )
    assert denied.status_code == 403


def test_technician_self_availability_and_schedule(client, db_session):
    make_admin(db_session)
    customer = make_customer(db_session)
    tech = make_technician(db_session)
    tech_headers = login(client, tech.username, "technician")
    cust_headers = login(client, customer.username, "customer")
    created = create_ticket(client, cust_headers)
    assert created["technician_id"] == tech.id
    schedule = client.get("/api/technician/schedule", headers=tech_headers)
    assert schedule.status_code == 200
    assert [t["id"] for t in schedule.json()["commitments"]] == [created["id"]]
    changed = client.patch(
        "/api/technician/availability",
        json={"availability": "on_leave"}, headers=tech_headers,
    )
    assert changed.status_code == 200
    assert changed.json()["availability"] == "on_leave"
    # Admin alerted about open tickets while on leave.
    admin_headers = login(client, "admin1", "admin")
    notes = client.get("/api/notifications", headers=admin_headers)
    assert any("إجازة" in n["title"] for n in notes.json())
    # Customer has no technician endpoints.
    denied = client.get("/api/technician/schedule", headers=cust_headers)
    assert denied.status_code == 403


# --- manual override ----------------------------------------------------------

def test_manual_assign_mismatch_warning_then_override(client, db_session):
    admin = make_admin(db_session)
    customer = make_customer(db_session)
    elec = _profile(
        db_session, make_technician(db_session, "elec2"),
        specialties=["الكهرباء"],
    )
    cust_headers = login(client, customer.username, "customer")
    created = create_ticket(client, cust_headers)  # waiting: plumbing
    assert created["status"] == "new"
    admin_headers = login(client, admin.username, "admin")
    warned = client.post(
        f"/api/admin/tickets/{created['id']}/assign-technician",
        json={"technician_id": elec.id, "reason": "لا يوجد سباك اليوم"},
        headers=admin_headers,
    )
    assert warned.status_code == 409
    assert "عدم تطابق" in warned.json()["detail"]
    forced = client.post(
        f"/api/admin/tickets/{created['id']}/assign-technician",
        json={"technician_id": elec.id, "reason": "لا يوجد سباك اليوم",
              "confirm_mismatch": True},
        headers=admin_headers,
    )
    assert forced.status_code == 200, forced.text
    assert forced.json()["technician_id"] == elec.id
    assert forced.json()["waiting_reason"] is None
    audit = client.get(
        "/api/admin/audit-log?action=ticket.assigned_manual",
        headers=admin_headers,
    )
    entry = audit.json()[0]
    assert "override_confirmed" in (entry["after"] or "")
    assert entry["reason"] == "لا يوجد سباك اليوم"


# --- buildings board ----------------------------------------------------------

def test_buildings_board_admin_only_and_counts(client, db_session):
    admin = make_admin(db_session)
    customer = make_customer(db_session, building_number="10",
                             apartment_number="5")
    other = make_customer(db_session, "cust2", building_number="10",
                          apartment_number="6")
    tech = make_technician(db_session)
    _ticket(db_session, customer, status=TicketStatus.ASSIGNED,
            technician_id=tech.id)
    _ticket(db_session, customer, status=TicketStatus.COMPLETED,
            severity=TicketSeverity.CRITICAL)
    _ticket(db_session, other, apartment="6", status=TicketStatus.NEW,
            severity=TicketSeverity.CRITICAL,
            priority=TicketPriority.URGENT)
    admin_headers = login(client, admin.username, "admin")
    board = client.get("/api/admin/buildings", headers=admin_headers)
    assert board.status_code == 200
    building = board.json()[0]
    assert building["building_number"] == "10"
    assert building["open_tickets"] == 2
    assert building["critical_open"] == 1
    assert building["completed_tickets"] == 1
    units = {u["apartment_number"]: u for u in building["units"]}
    assert units["5"]["customers"][0]["id"] == customer.id
    assert units["5"]["latest_ticket"] is not None
    assert units["6"]["critical_open"] == 1
    cust_headers = login(client, customer.username, "customer")
    assert client.get(
        "/api/admin/buildings", headers=cust_headers
    ).status_code == 403
    assert client.get("/api/admin/buildings").status_code == 401


# --- reports ------------------------------------------------------------------

def test_performance_report_calculations_and_csv(client, db_session):
    admin = make_admin(db_session)
    customer = make_customer(db_session)
    tech = make_technician(db_session)
    now = datetime.now(timezone.utc)
    created = now - timedelta(hours=10)
    ticket = _ticket(
        db_session, customer, status=TicketStatus.COMPLETED,
        technician_id=tech.id, created_at=created,
        responded_at=created + timedelta(hours=2),
        started_at=created + timedelta(hours=4),
        completed_at=created + timedelta(hours=8),
        resolution_due_at=created + timedelta(hours=6),
        completion_count=1,
    )
    from app.models.ticket_assignment import (
        AssignmentStatus,
        TicketAssignment,
    )
    from app.models.ticket_rating import TicketRating

    db_session.add_all([
        TicketAssignment(ticket_id=ticket.id, technician_id=tech.id,
                         status=AssignmentStatus.COMPLETED),
        TicketAssignment(ticket_id=ticket.id, technician_id=tech.id,
                         status=AssignmentStatus.REJECTED),
        TicketRating(ticket_id=ticket.id, customer_id=customer.id,
                     technician_id=tech.id, completion_number=1, stars=4),
    ])
    db_session.commit()
    headers = login(client, admin.username, "admin")
    report = client.get("/api/admin/reports/performance", headers=headers)
    assert report.status_code == 200
    body = report.json()
    assert body["kpis"]["total_tickets"] == 1
    assert body["kpis"]["avg_response_hours"] == 2.0
    assert body["kpis"]["avg_repair_hours"] == 8.0
    assert body["kpis"]["sla_breaches"] == 1
    assert body["kpis"]["rating_average"] == 4.0
    row = body["technicians"][0]
    assert row["accepted"] == 1 and row["rejected"] == 1
    assert row["acceptance_rate"] == 50.0
    assert row["avg_work_hours"] == 4.0
    assert body["by_type"][0]["name"] == "السباكة"
    assert body["by_building"][0]["name"] == "10"
    # Date filter excludes it.
    past = (now - timedelta(days=30)).isoformat()
    filtered = client.get(
        "/api/admin/reports/performance",
        params={"date_to": past}, headers=headers,
    )
    assert filtered.json()["kpis"]["total_tickets"] == 0
    csv_response = client.get(
        "/api/admin/reports/performance.csv", headers=headers
    )
    assert csv_response.status_code == 200
    assert csv_response.content.startswith(b"\xef\xbb\xbf")
    assert "الفني" in csv_response.content.decode("utf-8-sig")
    assert client.get("/api/admin/reports/performance").status_code == 401
