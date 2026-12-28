"""Admin daily-control operations: classification edits with a safety
floor, bulk actions with per-ticket results, SLA alerts queue and
filtered export rows. Every mutation is audited and recorded in the
ticket history inside the same transaction.
"""

import csv
import io
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.notification import NotificationType
from app.models.ticket import Ticket, TicketPriority, TicketSeverity, TicketStatus
from app.models.ticket_history import TicketEventType
from app.services import notification_service, sla_service
from app.services.analysis_service import MAINTENANCE_TYPES, SEVERITY_TO_PRIORITY
from app.services.audit_service import record_audit
from app.services.errors import ServiceError
from app.services.history_service import record_history
from app.services.transactions import write_transaction

_SEVERITY_ORDER = [
    TicketSeverity.LOW,
    TicketSeverity.MEDIUM,
    TicketSeverity.HIGH,
    TicketSeverity.CRITICAL,
]
_PRIORITY_ORDER = [
    TicketPriority.LOW,
    TicketPriority.NORMAL,
    TicketPriority.HIGH,
    TicketPriority.URGENT,
]

SEVERITY_LABELS = {
    TicketSeverity.LOW: "منخفضة",
    TicketSeverity.MEDIUM: "متوسطة",
    TicketSeverity.HIGH: "عالية",
    TicketSeverity.CRITICAL: "حرجة",
}
PRIORITY_LABELS = {
    TicketPriority.LOW: "منخفضة",
    TicketPriority.NORMAL: "عادية",
    TicketPriority.HIGH: "عالية",
    TicketPriority.URGENT: "عاجلة",
}
STATUS_LABELS = {
    TicketStatus.NEW: "بانتظار الإسناد",
    TicketStatus.ASSIGNED: "مُسند — بانتظار قبول الفني",
    TicketStatus.ACCEPTED: "مقبول من الفني",
    TicketStatus.IN_PROGRESS: "قيد التنفيذ",
    TicketStatus.COMPLETED: "مكتمل",
    TicketStatus.CANCELLED: "ملغى",
}


def _classification_snapshot(ticket: Ticket) -> dict:
    return {
        "maintenance_type": ticket.maintenance_type,
        "severity": ticket.severity.value,
        "priority": ticket.priority.value,
    }


def _validate_floor(ticket: Ticket, severity: TicketSeverity,
                    priority: TicketPriority) -> None:
    floor = ticket.severity_floor or TicketSeverity.LOW
    if _SEVERITY_ORDER.index(severity) < _SEVERITY_ORDER.index(floor):
        raise ServiceError(
            422,
            "لا يمكن تخفيض الخطورة دون الحد الذي حددته قواعد السلامة "
            f"({SEVERITY_LABELS[floor]}) لهذا البلاغ",
        )
    priority_floor = SEVERITY_TO_PRIORITY[floor]
    if _PRIORITY_ORDER.index(priority) < _PRIORITY_ORDER.index(priority_floor):
        raise ServiceError(
            422,
            "لا يمكن تخفيض الأولوية دون ما يقابل حد السلامة "
            f"({PRIORITY_LABELS[priority_floor]}) لهذا البلاغ",
        )


def _apply_classification(
    db: Session,
    ticket: Ticket,
    *,
    admin_id: int,
    maintenance_type: str | None,
    severity: TicketSeverity | None,
    priority: TicketPriority | None,
    reason: str,
    action: str,
) -> Ticket:
    """Caller holds the write transaction."""
    before = _classification_snapshot(ticket)
    new_type = maintenance_type or ticket.maintenance_type
    if new_type not in MAINTENANCE_TYPES:
        raise ServiceError(422, "نوع الصيانة يجب أن يكون من التصنيفات المعتمدة")
    new_severity = severity or ticket.severity
    if priority is not None:
        new_priority = priority
    elif severity is not None:
        new_priority = SEVERITY_TO_PRIORITY[new_severity]
    else:
        new_priority = ticket.priority
    _validate_floor(ticket, new_severity, new_priority)

    ticket.maintenance_type = new_type
    ticket.severity = new_severity
    ticket.priority = new_priority
    ticket.classification_source = "admin"
    # Deadlines count from creation, not from the edit moment.
    base = ticket.created_at or datetime.now(timezone.utc)
    sla_service.apply_sla_deadlines(ticket, base)
    db.flush()
    after = _classification_snapshot(ticket)
    if after == before:
        return ticket
    record_history(
        db, ticket, TicketEventType.CLASSIFICATION_UPDATED,
        actor_id=admin_id,
        details=(
            "عدّلت الإدارة التصنيف: "
            f"النوع {before['maintenance_type']} ← {after['maintenance_type']}، "
            f"الخطورة {before['severity']} ← {after['severity']}، "
            f"الأولوية {before['priority']} ← {after['priority']}. "
            f"السبب: {reason}"
        ),
    )
    record_audit(
        db, actor_id=admin_id, action=action,
        entity_type="ticket", entity_id=ticket.id,
        before=before, after=after, reason=reason,
    )
    message = (
        f"عدّلت الإدارة تصنيف البلاغ رقم {ticket.id}: "
        f"{after['maintenance_type']}، خطورة "
        f"{SEVERITY_LABELS[new_severity]}، أولوية "
        f"{PRIORITY_LABELS[new_priority]}."
    )
    notification_service.notify(
        db, ticket.customer_id, NotificationType.CLASSIFICATION_UPDATED,
        "حُدّث تصنيف بلاغك", message, ticket_id=ticket.id,
    )
    if ticket.technician_id is not None:
        notification_service.notify(
            db, ticket.technician_id,
            NotificationType.CLASSIFICATION_UPDATED,
            "حُدّث تصنيف بلاغ مسند إليك", message, ticket_id=ticket.id,
        )
    db.flush()
    return ticket


def admin_update_classification(
    db: Session,
    ticket_id: int,
    admin_id: int,
    *,
    maintenance_type: str | None,
    severity: TicketSeverity | None,
    priority: TicketPriority | None,
    reason: str,
) -> Ticket:
    if maintenance_type is None and severity is None and priority is None:
        raise ServiceError(422, "حدّد حقلًا واحدًا على الأقل لتعديله")
    with write_transaction(db):
        ticket = db.get(Ticket, ticket_id)
        if ticket is None:
            raise ServiceError(404, "البلاغ غير موجود")
        _apply_classification(
            db, ticket, admin_id=admin_id,
            maintenance_type=maintenance_type, severity=severity,
            priority=priority, reason=reason,
            action="ticket.classification_updated",
        )
    return db.get(Ticket, ticket_id)


def bulk_assign(db: Session, ticket_ids: list[int], admin_id: int) -> dict:
    """Assign each waiting ticket (automatic technician choice), one
    transaction per ticket; failures are reported, not fatal."""
    from app.services.ticket_service import admin_assign_ticket

    results = []
    for ticket_id in dict.fromkeys(ticket_ids):
        try:
            ticket = admin_assign_ticket(db, ticket_id, admin_id)
            results.append({
                "ticket_id": ticket_id, "ok": True,
                "technician_id": ticket.technician_id, "error": None,
            })
        except ServiceError as error:
            db.rollback()
            results.append({
                "ticket_id": ticket_id, "ok": False,
                "technician_id": None, "error": error.detail,
            })
    return {
        "results": results,
        "succeeded": sum(1 for r in results if r["ok"]),
        "failed": sum(1 for r in results if not r["ok"]),
    }


def bulk_priority(
    db: Session,
    ticket_ids: list[int],
    admin_id: int,
    *,
    priority: TicketPriority,
    reason: str,
) -> dict:
    results = []
    for ticket_id in dict.fromkeys(ticket_ids):
        try:
            with write_transaction(db):
                ticket = db.get(Ticket, ticket_id)
                if ticket is None:
                    raise ServiceError(404, "البلاغ غير موجود")
                if ticket.status in (
                    TicketStatus.COMPLETED, TicketStatus.CANCELLED
                ):
                    raise ServiceError(409, "لا يمكن تعديل بلاغ مغلق")
                _apply_classification(
                    db, ticket, admin_id=admin_id,
                    maintenance_type=None, severity=None,
                    priority=priority, reason=reason,
                    action="ticket.bulk_priority_updated",
                )
            results.append({"ticket_id": ticket_id, "ok": True, "error": None})
        except ServiceError as error:
            db.rollback()
            results.append({
                "ticket_id": ticket_id, "ok": False, "error": error.detail,
            })
    return {
        "results": results,
        "succeeded": sum(1 for r in results if r["ok"]),
        "failed": sum(1 for r in results if not r["ok"]),
    }


def admin_alerts(db: Session, limit: int = 20) -> dict:
    """Critical/overdue queue for the admin dashboard. Runs the SLA
    escalation check first (opportunistic; no scheduler exists)."""
    from app.models.user import User, UserRole
    from app.services.ticket_service import list_tickets

    escalated_now = sla_service.run_escalation_check(db)
    # Phase 4: due preventive plans generate tickets opportunistically
    # on the same admin read (no serverless scheduler).
    from app.services import preventive_service

    preventive_generated = preventive_service.run_due_check(db)
    from app.models.preventive import PreventivePlan

    now_preventive = datetime.now(timezone.utc)
    active_plans = (
        db.query(PreventivePlan)
        .filter(
            PreventivePlan.is_active.is_(True),
            PreventivePlan.deleted_at.is_(None),
        )
        .all()
    )
    preventive_due = sum(
        1 for plan in active_plans
        if preventive_service.due_state(plan, now_preventive)
        in ("due", "overdue")
    )
    admin = db.query(User).filter(User.role == UserRole.ADMIN).first()
    now = datetime.now(timezone.utc)
    open_tickets = (
        db.query(Ticket)
        .filter(Ticket.status.in_(sla_service.OPEN_STATUSES))
        .all()
    )
    critical = [t for t in open_tickets if t.severity == TicketSeverity.CRITICAL]
    overdue = [
        t for t in open_tickets
        if sla_service.computed_escalation_level(t, now) > 0
    ]
    response_overdue = [
        t for t in open_tickets
        if sla_service.computed_escalation_level(t, now) == 1
    ]
    resolution_overdue = [
        t for t in open_tickets
        if sla_service.computed_escalation_level(t, now) >= 2
    ]
    waiting = [t for t in open_tickets if t.status == TicketStatus.NEW]
    queue = []
    if admin is not None:
        urgent = list_tickets(
            db, admin, limit=limit, sort="urgency",
        )
        queue = [
            t for t in urgent
            if t.status in sla_service.OPEN_STATUSES
            and (
                t.severity == TicketSeverity.CRITICAL
                or sla_service.computed_escalation_level(t, now) > 0
            )
        ][:limit]
    return {
        "critical_open": len(critical),
        "overdue": len(overdue),
        "response_overdue": len(response_overdue),
        "resolution_overdue": len(resolution_overdue),
        "waiting_assignment": len(waiting),
        "escalated_now": escalated_now,
        "preventive_due": preventive_due,
        "preventive_generated_now": preventive_generated,
        "queue": queue,
    }


def tickets_to_csv(tickets: list[Ticket]) -> bytes:
    """Excel-compatible CSV (UTF-8 BOM so Arabic opens correctly)."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow([
        "رقم البلاغ", "العنوان", "الوصف", "نوع الصيانة", "المبنى",
        "الشقة", "الخطورة", "الأولوية", "الحالة", "العميل", "الفني",
        "مهلة الاستجابة", "مهلة الإصلاح", "حالة SLA", "تاريخ الإنشاء",
        "تاريخ الإكمال",
    ])
    for ticket in tickets:
        state = sla_service.sla_state(ticket)
        writer.writerow([
            ticket.id, ticket.title, ticket.description,
            ticket.maintenance_type, ticket.building_number,
            ticket.apartment_number, SEVERITY_LABELS[ticket.severity],
            PRIORITY_LABELS[ticket.priority], STATUS_LABELS[ticket.status],
            ticket.customer.full_name if ticket.customer else "",
            ticket.technician.full_name if ticket.technician else "",
            ticket.response_due_at.isoformat() if ticket.response_due_at else "",
            ticket.resolution_due_at.isoformat()
            if ticket.resolution_due_at else "",
            state["sla_state"],
            ticket.created_at.isoformat() if ticket.created_at else "",
            ticket.completed_at.isoformat() if ticket.completed_at else "",
        ])
    return buffer.getvalue().encode("utf-8-sig")
