"""Phase 4: preventive plans, costs/parts, ML review."""

from datetime import datetime, timedelta, timezone

from helpers import (
    create_ticket,
    login,
    make_admin,
    make_customer,
    make_technician,
)
from app.models.audit_log import AuditLog
from app.models.costs import Part, TicketCostEntry
from app.models.preventive import PreventiveOccurrence, PreventivePlan
from app.models.ticket import Ticket


def _admin(client, db):
    make_admin(db)
    return login(client, "admin1", "admin")


def _plan_payload(customer_id=None, tech_id=None, due=None, **over):
    payload = {
        "title": "فحص التكييف الدوري",
        "maintenance_type": "التكييف",
        "building_number": "10",
        "apartment_number": "5",
        "customer_id": customer_id,
        "frequency_kind": "monthly",
        "next_due_at": (
            due or datetime.now(timezone.utc) - timedelta(hours=2)
        ).isoformat(),
        "preferred_technician_id": tech_id,
        "checklist": "تنظيف الفلاتر وفحص التبريد",
        "is_active": True,
    }
    payload.update(over)
    return payload


def test_preventive_generation_dedupe_and_completion_advances(client, db_session):
    admin_h = _admin(client, db_session)
    customer = make_customer(db_session)
    tech = make_technician(db_session)
    created = client.post(
        "/api/admin/preventive-plans",
        json=_plan_payload(customer.id, tech.id),
        headers=admin_h,
    )
    assert created.status_code == 201, created.text
    plan_id = created.json()["id"]

    # Listing auto-generates the due ticket exactly once.
    listing = client.get("/api/admin/preventive-plans", headers=admin_h)
    assert listing.status_code == 200
    plan = listing.json()["plans"][0]
    ticket_id = plan["last_ticket_id"]
    assert ticket_id
    again = client.post(
        f"/api/admin/preventive-plans/{plan_id}/generate", headers=admin_h
    )
    assert again.json() == {
        "ticket_id": ticket_id,
        "occurrence_id": again.json()["occurrence_id"],
        "generated": False,
    }
    assert db_session.query(Ticket).count() == 1
    ticket = db_session.get(Ticket, ticket_id)
    assert ticket.source == "preventive"
    assert ticket.preventive_plan_id == plan_id
    assert ticket.technician_id == tech.id  # preferred technician
    assert ticket.severity.value == "low"

    # Customer sees the upcoming visit and the generated ticket.
    cust_h = login(client, "cust1", "customer")
    upcoming = client.get("/api/preventive/upcoming", headers=cust_h)
    assert [p["id"] for p in upcoming.json()["plans"]] == [plan_id]

    # Complete it: plan advances to a future due date.
    tech_h = login(client, "tech1", "technician")
    assert client.post(
        f"/api/tickets/{ticket_id}/accept", headers=tech_h
    ).status_code == 200
    assert client.post(
        f"/api/tickets/{ticket_id}/start", headers=tech_h
    ).status_code == 200
    assert client.post(
        f"/api/tickets/{ticket_id}/complete", headers=tech_h
    ).status_code == 200
    db_session.expire_all()
    plan_row = db_session.get(PreventivePlan, plan_id)
    due = plan_row.next_due_at
    if due.tzinfo is None:
        due = due.replace(tzinfo=timezone.utc)
    assert due > datetime.now(timezone.utc)
    occurrence = db_session.query(PreventiveOccurrence).one()
    assert occurrence.status.value == "completed"


def test_preventive_skip_postpone_pause_and_permissions(client, db_session):
    admin_h = _admin(client, db_session)
    customer = make_customer(db_session)
    future = datetime.now(timezone.utc) + timedelta(days=3)
    created = client.post(
        "/api/admin/preventive-plans",
        json=_plan_payload(customer.id, due=future,
                           frequency_kind="custom", interval_days=45),
        headers=admin_h,
    )
    assert created.status_code == 201, created.text
    plan_id = created.json()["id"]
    assert created.json()["interval_days"] == 45
    assert created.json()["due_state"] == "scheduled"

    cust_h = login(client, "cust1", "customer")
    assert client.get(
        "/api/admin/preventive-plans", headers=cust_h
    ).status_code == 403
    assert client.post(
        "/api/admin/preventive/check", headers=cust_h
    ).status_code == 403

    postponed_to = future + timedelta(days=10)
    resp = client.post(
        f"/api/admin/preventive-plans/{plan_id}/postpone",
        json={"next_due_at": postponed_to.isoformat(),
              "reason": "العميل مسافر"},
        headers=admin_h,
    )
    assert resp.status_code == 200, resp.text

    resp = client.post(
        f"/api/admin/preventive-plans/{plan_id}/skip",
        json={"reason": "تم الفحص خارج النظام"},
        headers=admin_h,
    )
    assert resp.status_code == 200, resp.text
    occurrences = client.get(
        f"/api/admin/preventive-plans/{plan_id}/occurrences",
        headers=admin_h,
    ).json()
    statuses = {o["status"] for o in occurrences}
    assert statuses == {"postponed", "skipped"}

    assert client.post(
        f"/api/admin/preventive-plans/{plan_id}/pause", headers=admin_h
    ).json()["due_state"] == "paused"
    assert client.post(
        f"/api/admin/preventive-plans/{plan_id}/generate",
        headers=admin_h,
    ).status_code == 409
    assert client.delete(
        f"/api/admin/preventive-plans/{plan_id}", headers=admin_h
    ).status_code == 204
    assert client.get(
        "/api/admin/preventive-plans", headers=admin_h
    ).json()["plans"] == []
    actions = {
        row.action for row in db_session.query(AuditLog).all()
    }
    assert "preventive_cycle_skipped" in actions
    assert "preventive_plan_deleted" in actions


def test_costs_parts_stock_approval_and_customer_visibility(client, db_session):
    admin_h = _admin(client, db_session)
    make_customer(db_session)
    tech = make_technician(db_session)
    cust_h = login(client, "cust1", "customer")
    ticket = create_ticket(client, cust_h)
    ticket_id = ticket["id"]
    db_session.expire_all()
    assert db_session.get(Ticket, ticket_id).technician_id == tech.id
    tech_h = login(client, "tech1", "technician")

    part = client.post(
        "/api/admin/parts",
        json={"name": "وصلة", "default_price_halalas": 2500,
              "stock_qty": 3, "low_stock_threshold": 1},
        headers=admin_h,
    )
    assert part.status_code == 201, part.text
    part_id = part.json()["id"]

    # Technician adds a part entry: stock decrements, total in halalas.
    entry = client.post(
        f"/api/tickets/{ticket_id}/costs",
        json={"kind": "part", "part_id": part_id, "description": "وصلة",
              "quantity": 2, "unit_price_halalas": 2500},
        headers=tech_h,
    )
    assert entry.status_code == 201, entry.text
    assert entry.json()["total_halalas"] == 5000
    entry_id = entry.json()["id"]
    db_session.expire_all()
    assert db_session.get(Part, part_id).stock_qty == 1

    # Insufficient stock is refused.
    too_many = client.post(
        f"/api/tickets/{ticket_id}/costs",
        json={"kind": "part", "part_id": part_id, "description": "وصلة",
              "quantity": 5, "unit_price_halalas": 2500},
        headers=tech_h,
    )
    assert too_many.status_code == 409

    # Customer sees nothing until admin approves AND marks visible.
    view = client.get(f"/api/tickets/{ticket_id}/costs", headers=cust_h)
    assert view.json()["entries"] == []
    assert view.json()["customer_visible_total_halalas"] is None
    assert client.post(
        f"/api/tickets/{ticket_id}/costs/{entry_id}/approve",
        headers=tech_h,
    ).status_code == 403
    assert client.post(
        f"/api/tickets/{ticket_id}/costs/{entry_id}/approve",
        headers=admin_h,
    ).status_code == 200
    view = client.get(f"/api/tickets/{ticket_id}/costs", headers=cust_h)
    assert view.json()["customer_visible_total_halalas"] is None
    assert client.patch(
        f"/api/admin/tickets/{ticket_id}/cost-visibility",
        json={"visible": True}, headers=admin_h,
    ).status_code == 200
    view = client.get(f"/api/tickets/{ticket_id}/costs", headers=cust_h)
    assert view.json()["customer_visible_total_halalas"] == 5000
    assert view.json()["entries"] == []

    # Approved entry: technician cannot delete; admin delete restores stock.
    assert client.delete(
        f"/api/tickets/{ticket_id}/costs/{entry_id}", headers=tech_h
    ).status_code == 409
    assert client.delete(
        f"/api/tickets/{ticket_id}/costs/{entry_id}", headers=admin_h
    ).status_code == 204
    db_session.expire_all()
    assert db_session.get(Part, part_id).stock_qty == 3

    # Labor entry + report.
    labor = client.post(
        f"/api/tickets/{ticket_id}/costs",
        json={"kind": "labor", "description": "أجرة فني",
              "quantity": 1, "unit_price_halalas": 15000},
        headers=admin_h,
    )
    assert labor.status_code == 201
    report = client.get("/api/admin/reports/costs", headers=admin_h).json()
    assert report["total_draft_halalas"] == 15000
    assert report["by_building"][0]["key"] == "10"
    csv_resp = client.get(
        "/api/admin/reports/costs.csv", headers=admin_h
    )
    assert csv_resp.status_code == 200
    assert csv_resp.content.startswith("﻿".encode("utf-8"))


def test_ml_suggestion_persisted_review_queue_and_export(client, db_session):
    admin_h = _admin(client, db_session)
    make_customer(db_session)
    make_technician(db_session)
    cust_h = login(client, "cust1", "customer")
    ticket = create_ticket(
        client, cust_h,
        description="المكيف لا يبرد والهواء ساخن منذ أمس ورقمي 0501234567",
    )
    ticket_id = ticket["id"]
    db_session.expire_all()
    row = db_session.get(Ticket, ticket_id)
    # Rules decided; ML suggestion persisted separately (may be None
    # only if the params file is unavailable in this environment).
    assert row.rules_category == "التكييف"
    assert row.maintenance_type == "التكييف"
    if row.ml_category_ar is None:
        # Force a disagreement to exercise review regardless.
        row.ml_category = "Plumbing"
        row.ml_category_ar = "السباكة"
        row.ml_confidence = 0.4
        row.ml_low_confidence = True
        row.ml_model_version = "test"
        db_session.commit()
    else:
        # Make it queue-eligible deterministically.
        row.ml_low_confidence = True
        db_session.commit()

    assert client.get(
        "/api/admin/ml-review/queue", headers=cust_h
    ).status_code == 403
    queue = client.get("/api/admin/ml-review/queue", headers=admin_h).json()
    assert queue["total"] == 1
    assert queue["items"][0]["ticket_id"] == ticket_id

    reviewed = client.post(
        f"/api/admin/ml-review/{ticket_id}",
        json={"choice": "accept_rules", "note": "وصف واضح"},
        headers=admin_h,
    )
    assert reviewed.status_code == 200, reviewed.text
    assert reviewed.json()["final_label"] == "التكييف"
    # Review never changed severity/priority/type.
    db_session.expire_all()
    row = db_session.get(Ticket, ticket_id)
    assert row.maintenance_type == "التكييف"
    assert row.ml_final_label == "التكييف"

    metrics = client.get(
        "/api/admin/ml-review/metrics", headers=admin_h
    ).json()
    assert metrics["reviewed"] == 1
    assert metrics["queue_count"] == 0
    assert metrics["retrain_gate"]["ready"] is False
    assert metrics["reviewed_by_category"]["التكييف"] == 1

    export = client.get(
        "/api/admin/ml-review/export?format=jsonl", headers=admin_h
    )
    assert export.status_code == 200
    assert "real_reviewed" in export.text
    assert "0501234567" not in export.text  # phone scrubbed
    actions = {r.action for r in db_session.query(AuditLog).all()}
    assert "ml_suggestion_reviewed" in actions
    assert "ml_training_export" in actions
