"""New intake flow: residence from account, system-rule classification,
review-before-create, guided conversation, immediate emergency escalation.
"""

from app.models.emergency import EmergencyEvent
from app.models.notification import Notification, NotificationType
from app.models.ticket import Ticket, TicketPriority, TicketSeverity
from app.services.analysis_service import (
    analyze_description,
    max_severity,
    merge_analyses,
)
from helpers import login, make_admin, make_customer, make_technician


def _setup(db_session, building="10", apartment="5"):
    make_admin(db_session)
    make_technician(db_session)
    make_customer(db_session, building_number=building, apartment_number=apartment)


def test_create_without_building_or_apartment_input(client, db_session):
    """1+2: no residence input; snapshot comes from the right account."""
    _setup(db_session, building="12", apartment="304")
    cust_h = login(client, "cust1", "customer")

    analysis = client.post(
        "/api/tickets/analyze",
        json={"description": "يوجد تسرب ماء من سقف الحمام منذ الصباح"},
        headers=cust_h,
    )
    assert analysis.status_code == 200, analysis.text
    summary = analysis.json()
    assert summary["building_number"] == "12"
    assert summary["apartment_number"] == "304"
    # Review step creates no ordinary ticket.
    assert db_session.query(Ticket).count() == 0

    created = client.post(
        "/api/tickets",
        json={
            "description": "يوجد تسرب ماء من سقف الحمام منذ الصباح",
            "confirmed": True,
        },
        headers=cust_h,
    )
    assert created.status_code == 201, created.text
    ticket = created.json()
    assert ticket["building_number"] == "12"
    assert ticket["apartment_number"] == "304"
    assert ticket["maintenance_type"] == "السباكة"
    assert ticket["fault_location"] == "الحمام"
    assert ticket["started_since"] == "منذ الصباح"


def test_client_cannot_send_classification_or_residence(client, db_session):
    """3: client-sent severity/priority/type/residence are rejected."""
    _setup(db_session)
    cust_h = login(client, "cust1", "customer")
    for extra in [
        {"severity": "low"},
        {"priority": "low"},
        {"maintenance_type": "الدهانات"},
        {"building_number": "99"},
        {"apartment_number": "99"},
    ]:
        response = client.post(
            "/api/tickets",
            json={
                "description": "يوجد تسرب ماء في الحمام",
                "confirmed": True,
                **extra,
            },
            headers=cust_h,
        )
        assert response.status_code == 422, (extra, response.text)
    assert db_session.query(Ticket).count() == 0


def test_severity_priority_rules_and_mapping():
    """4: system rules classify and priority is bound to severity."""
    cases = [
        ("تقشر بسيط في دهان الصالة", "الدهانات", "low", "low"),
        ("تسرب ماء أسفل مغسلة الحمام", "السباكة", "medium", "normal"),
        ("انقطاع الكهرباء عن الشقة بالكامل", "الكهرباء", "high", "high"),
        ("يوجد شرر من لوحة الكهرباء", "الكهرباء", "critical", "urgent"),
        ("المكيف لا يبرد منذ أمس", "التكييف", "medium", "normal"),
        ("باب الخزانة مكسور في غرفة النوم", "النجارة", "medium", "normal"),
        ("المصعد متوقف ولا يعمل", "المصاعد", "high", "high"),
        ("تشقق في جدار الصالة", "الأعمال المدنية والإنشائية", "medium", "normal"),
    ]
    for description, type_name, severity, priority in cases:
        result = analyze_description(description)
        assert result.maintenance_type == type_name, description
        assert result.severity.value == severity, description
        assert result.priority.value == priority, description
        assert result.engine == "system_rules"


def test_severity_never_lowered():
    assert max_severity(TicketSeverity.CRITICAL, TicketSeverity.LOW) is (
        TicketSeverity.CRITICAL
    )
    critical = analyze_description("يوجد شرر من المقبس في المطبخ")
    calm = analyze_description("تقشر بسيط في الدهان")
    merged = merge_analyses(critical, calm)
    assert merged.severity is TicketSeverity.CRITICAL
    assert merged.priority is TicketPriority.URGENT
    assert merged.is_emergency


def test_no_ticket_before_customer_confirmation(client, db_session):
    """5+8: manual flow needs review then explicit confirmation."""
    _setup(db_session)
    cust_h = login(client, "cust1", "customer")
    unconfirmed = client.post(
        "/api/tickets",
        json={"description": "تسرب ماء في المطبخ", "confirmed": False},
        headers=cust_h,
    )
    assert unconfirmed.status_code == 422
    assert db_session.query(Ticket).count() == 0


def test_conversation_extracts_without_repeating_questions(client, db_session):
    """6+7: example from the spec; known info is not asked again."""
    _setup(db_session)
    cust_h = login(client, "cust1", "customer")
    response = client.post(
        "/api/tickets/conversation",
        json={"messages": ["يوجد تسرب ماء من سقف الحمام منذ الصباح"]},
        headers=cust_h,
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["ready_to_confirm"] is True
    summary = body["summary"]
    assert summary["maintenance_type"] == "السباكة"
    assert summary["fault_location"] == "الحمام"
    assert summary["started_since"] == "منذ الصباح"
    assert summary["clarifying_question"] is None
    assert db_session.query(Ticket).count() == 0

    # Vague first message: exactly one clarifying question, then the
    # follow-up answer completes it without re-asking known facts.
    vague = client.post(
        "/api/tickets/conversation",
        json={"messages": ["عندي مشكلة في الشقة"]},
        headers=cust_h,
    ).json()
    assert vague["ready_to_confirm"] is False
    assert vague["summary"]["clarifying_question"]
    clarified = client.post(
        "/api/tickets/conversation",
        json={
            "messages": [
                "عندي مشكلة في الشقة",
                "المكيف في غرفة النوم لا يبرد منذ أمس",
            ]
        },
        headers=cust_h,
    ).json()
    assert clarified["ready_to_confirm"] is True
    assert clarified["summary"]["maintenance_type"] == "التكييف"
    assert clarified["summary"]["fault_location"] == "غرفة النوم"
    assert clarified["summary"]["clarifying_question"] is None


def test_critical_escalates_immediately_without_confirmation(client, db_session):
    """9: emergency recorded + admin notified at analysis time; no
    ordinary ticket, and confirming bypasses normal assignment."""
    _setup(db_session)
    cust_h = login(client, "cust1", "customer")
    admin_h = login(client, "admin1", "admin")

    analysis = client.post(
        "/api/tickets/analyze",
        json={"description": "أشم رائحة غاز قوية في المطبخ"},
        headers=cust_h,
    )
    assert analysis.status_code == 200, analysis.text
    summary = analysis.json()
    assert summary["is_emergency"] is True
    assert summary["severity"] == "critical"
    assert summary["priority"] == "urgent"
    assert summary["safety_instructions"]
    assert summary["emergency_id"] is not None
    # Escalated already, but no ordinary ticket before confirmation.
    assert db_session.query(EmergencyEvent).count() == 1
    assert db_session.query(Ticket).count() == 0
    admin_notes = (
        db_session.query(Notification)
        .filter(Notification.type == NotificationType.EMERGENCY_ESCALATED)
        .all()
    )
    assert admin_notes

    emergencies = client.get("/api/admin/emergencies", headers=admin_h)
    assert emergencies.status_code == 200
    assert emergencies.json()[0]["status"] == "escalated"

    # Re-analysis does not duplicate the escalation.
    client.post(
        "/api/tickets/analyze",
        json={"description": "أشم رائحة غاز قوية في المطبخ"},
        headers=cust_h,
    )
    assert db_session.query(EmergencyEvent).count() == 1

    created = client.post(
        "/api/tickets",
        json={
            "description": "أشم رائحة غاز قوية في المطبخ",
            "confirmed": True,
        },
        headers=cust_h,
    )
    assert created.status_code == 201, created.text
    ticket = created.json()
    assert ticket["severity"] == "critical"
    assert ticket["priority"] == "urgent"
    # Bypassed normal assignment despite an available technician.
    assert ticket["technician_id"] is None
    assert ticket["status"] == "new"
    event = db_session.query(EmergencyEvent).one()
    assert event.ticket_id == ticket["id"]
    assert event.status.value == "linked_to_ticket"


def test_customer_isolation_of_residence_and_tickets(client, db_session):
    """10: each customer sees only own residence/tickets/emergencies."""
    make_admin(db_session)
    make_technician(db_session)
    make_customer(db_session, "cust1", building_number="1", apartment_number="101")
    make_customer(db_session, "cust2", building_number="2", apartment_number="202")
    cust1_h = login(client, "cust1", "customer")
    cust2_h = login(client, "cust2", "customer")

    created = client.post(
        "/api/tickets",
        json={"description": "تسرب ماء في حمام الشقة", "confirmed": True},
        headers=cust1_h,
    ).json()
    assert created["building_number"] == "1"
    assert client.get(
        f"/api/tickets/{created['id']}", headers=cust2_h
    ).status_code == 404
    assert client.get("/api/tickets", headers=cust2_h).json() == []
    me2 = client.get("/api/auth/me", headers=cust2_h).json()
    assert me2["building_number"] == "2"
    assert me2["apartment_number"] == "202"
    # Emergencies list is admin-only.
    assert client.get("/api/admin/emergencies", headers=cust1_h).status_code == 403


def test_admin_sets_residence_at_customer_creation(client, db_session):
    make_admin(db_session)
    admin_h = login(client, "admin1", "admin")
    missing = client.post(
        "/api/admin/users/customers",
        json={
            "username": "newcust",
            "full_name": "عميل جديد",
            "password": "CustomerPassword123!",
        },
        headers=admin_h,
    )
    assert missing.status_code == 422
    created = client.post(
        "/api/admin/users/customers",
        json={
            "username": "newcust",
            "full_name": "عميل جديد",
            "password": "CustomerPassword123!",
            "building_number": "3",
            "apartment_number": "303",
        },
        headers=admin_h,
    )
    assert created.status_code == 201, created.text
    assert created.json()["building_number"] == "3"
    assert created.json()["apartment_number"] == "303"
