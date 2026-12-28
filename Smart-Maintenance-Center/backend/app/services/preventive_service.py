"""Scheduled preventive maintenance (Phase 4).

No serverless scheduler exists on the demo deployment, so due plans
are generated opportunistically when an admin reads the plans/alerts
or calls the protected check endpoint (an external cron may call it).
Each due cycle is one occurrence row unique per (plan, due_at), so
generation is idempotent. Generated tickets enter the normal
lifecycle/matching/SLA as routine low-severity work clearly marked
``source="preventive"``; completing one advances the plan.
"""

import calendar
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session, joinedload

from app.ai.classifier import classify as ml_classify
from app.models.notification import NotificationType
from app.models.preventive import (
    FrequencyKind,
    OccurrenceStatus,
    PreventiveOccurrence,
    PreventivePlan,
)
from app.models.ticket import (
    Ticket,
    TicketPriority,
    TicketSeverity,
    TicketStatus,
)
from app.models.ticket_history import TicketEventType
from app.models.user import User, UserRole
from app.services import notification_service, sla_service
from app.services.analysis_service import MAINTENANCE_TYPES
from app.services.assignment_service import (
    assign_specific_technician_in_transaction,
    assign_ticket_in_transaction,
    match_blockers,
)
from app.services.audit_service import record_audit
from app.services.errors import ServiceError
from app.services.history_service import record_history
from app.services.transactions import write_transaction

NOMINAL_DAYS = {
    FrequencyKind.WEEKLY: 7,
    FrequencyKind.MONTHLY: 30,
    FrequencyKind.QUARTERLY: 90,
}


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _aware(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _add_months(value: datetime, months: int) -> datetime:
    month = value.month - 1 + months
    year = value.year + month // 12
    month = month % 12 + 1
    day = min(value.day, calendar.monthrange(year, month)[1])
    return value.replace(year=year, month=month, day=day)


def advance_due(plan: PreventivePlan, from_due: datetime) -> datetime:
    """Next cycle date after ``from_due`` (calendar months for
    monthly/quarterly so e.g. Jan 31 -> Feb 28, not Mar 2)."""
    if plan.frequency_kind == FrequencyKind.MONTHLY:
        return _add_months(from_due, 1)
    if plan.frequency_kind == FrequencyKind.QUARTERLY:
        return _add_months(from_due, 3)
    days = plan.interval_days or NOMINAL_DAYS.get(plan.frequency_kind, 30)
    return from_due + timedelta(days=days)


def due_state(plan: PreventivePlan, now: datetime | None = None) -> str:
    if not plan.is_active or plan.deleted_at is not None:
        return "paused"
    now = now or _now()
    due = _aware(plan.next_due_at)
    if due is None or due > now:
        return "scheduled"
    # Due within the last day counts as due; older is overdue.
    return "overdue" if now - due > timedelta(days=1) else "due"


def _validate_plan_data(db: Session, data: dict, partial: bool = False) -> dict:
    cleaned = dict(data)
    if not partial or "maintenance_type" in cleaned:
        if cleaned.get("maintenance_type") not in MAINTENANCE_TYPES:
            raise ServiceError(422, "نوع الصيانة غير معتمد")
    kind = cleaned.get("frequency_kind")
    if kind is not None:
        kind = FrequencyKind(kind)
        cleaned["frequency_kind"] = kind
        if kind == FrequencyKind.CUSTOM:
            days = cleaned.get("interval_days")
            if not days or int(days) < 1 or int(days) > 3650:
                raise ServiceError(
                    422, "للدورية المخصصة حدّد عدد أيام بين 1 و3650"
                )
            cleaned["interval_days"] = int(days)
        else:
            cleaned["interval_days"] = NOMINAL_DAYS[kind]
    if cleaned.get("customer_id") is not None:
        customer = db.get(User, cleaned["customer_id"])
        if customer is None or customer.role != UserRole.CUSTOMER:
            raise ServiceError(422, "العميل المرتبط غير موجود")
    if cleaned.get("preferred_technician_id") is not None:
        tech = db.get(User, cleaned["preferred_technician_id"])
        if tech is None or tech.role != UserRole.TECHNICIAN:
            raise ServiceError(422, "الفني المفضل غير موجود")
    if cleaned.get("next_due_at") is not None:
        cleaned["next_due_at"] = _aware(cleaned["next_due_at"])
    for field in ("apartment_number", "checklist", "notes"):
        if cleaned.get(field) is not None:
            cleaned[field] = str(cleaned[field]).strip() or None
    return cleaned


def plan_to_dict(plan: PreventivePlan) -> dict:
    occurrences = plan.occurrences or []
    last_ticket_id = next(
        (o.ticket_id for o in occurrences if o.ticket_id), None
    )
    return {
        "id": plan.id,
        "title": plan.title,
        "maintenance_type": plan.maintenance_type,
        "building_number": plan.building_number,
        "apartment_number": plan.apartment_number,
        "customer_id": plan.customer_id,
        "customer_name": plan.customer.full_name if plan.customer else None,
        "frequency_kind": plan.frequency_kind.value
        if hasattr(plan.frequency_kind, "value")
        else str(plan.frequency_kind),
        "interval_days": plan.interval_days,
        "next_due_at": _aware(plan.next_due_at),
        "preferred_technician_id": plan.preferred_technician_id,
        "preferred_technician_name": (
            plan.preferred_technician.full_name
            if plan.preferred_technician
            else None
        ),
        "checklist": plan.checklist,
        "notes": plan.notes,
        "is_active": plan.is_active,
        "deleted_at": _aware(plan.deleted_at),
        "last_generated_at": _aware(plan.last_generated_at),
        "due_state": due_state(plan),
        "customer_confirmed_at": _aware(plan.customer_confirmed_at),
        "customer_reschedule_at": _aware(plan.customer_reschedule_at),
        "customer_reschedule_note": plan.customer_reschedule_note,
        "customer_reschedule_requested_at": _aware(
            plan.customer_reschedule_requested_at
        ),
        "occurrences_count": len(occurrences),
        "last_ticket_id": last_ticket_id,
        "created_at": _aware(plan.created_at),
        "updated_at": _aware(plan.updated_at),
    }


def _plans_query(db: Session):
    return db.query(PreventivePlan).options(
        joinedload(PreventivePlan.customer),
        joinedload(PreventivePlan.preferred_technician),
        joinedload(PreventivePlan.occurrences),
    )


def _get_plan(db: Session, plan_id: int) -> PreventivePlan:
    plan = _plans_query(db).filter(PreventivePlan.id == plan_id).first()
    if plan is None or plan.deleted_at is not None:
        raise ServiceError(404, "خطة الصيانة الدورية غير موجودة")
    return plan


def create_plan(db: Session, admin_id: int, data: dict) -> PreventivePlan:
    with write_transaction(db):
        cleaned = _validate_plan_data(db, data)
        plan = PreventivePlan(created_by=admin_id, **cleaned)
        db.add(plan)
        db.flush()
        record_audit(
            db, actor_id=admin_id, action="preventive_plan_created",
            entity_type="preventive_plan", entity_id=plan.id,
            after={"title": plan.title, "type": plan.maintenance_type,
                   "building": plan.building_number,
                   "next_due_at": str(plan.next_due_at)},
        )
        plan_id = plan.id
    return _get_plan(db, plan_id)


def update_plan(
    db: Session, plan_id: int, admin_id: int, data: dict
) -> PreventivePlan:
    with write_transaction(db):
        plan = _get_plan(db, plan_id)
        cleaned = _validate_plan_data(db, data, partial=True)
        before = {
            "title": plan.title, "next_due_at": str(plan.next_due_at),
            "is_active": plan.is_active,
        }
        due_changed = (
            "next_due_at" in cleaned
            and _aware(cleaned["next_due_at"]) != _aware(plan.next_due_at)
        )
        for field, value in cleaned.items():
            setattr(plan, field, value)
        if due_changed:
            _clear_customer_confirmation(plan)
        db.flush()
        record_audit(
            db, actor_id=admin_id, action="preventive_plan_updated",
            entity_type="preventive_plan", entity_id=plan.id,
            before=before,
            after={"title": plan.title,
                   "next_due_at": str(plan.next_due_at),
                   "is_active": plan.is_active},
        )
    return _get_plan(db, plan_id)


def _generate_in_transaction(
    db: Session, plan: PreventivePlan, actor_id: int | None
) -> tuple[PreventiveOccurrence, bool]:
    """Generate the ticket for the plan's current due cycle.

    Returns (occurrence, created_now). Idempotent per due cycle."""
    due = _aware(plan.next_due_at)
    existing = (
        db.query(PreventiveOccurrence)
        .filter(
            PreventiveOccurrence.plan_id == plan.id,
            PreventiveOccurrence.due_at == due,
        )
        .first()
    )
    if existing is not None:
        return existing, False

    occurrence = PreventiveOccurrence(
        plan_id=plan.id, due_at=due, status=OccurrenceStatus.GENERATED,
        generated_at=_now(),
    )
    db.add(occurrence)
    db.flush()

    owner_id = plan.customer_id or plan.created_by or actor_id
    description = (
        f"صيانة دورية مجدولة: {plan.title}."
        + (f" قائمة الفحص: {plan.checklist}" if plan.checklist else "")
        + (f" ملاحظات: {plan.notes}" if plan.notes else "")
    )
    ticket = Ticket(
        title=f"صيانة دورية: {plan.title}"[:150],
        description=description,
        maintenance_type=plan.maintenance_type,
        building_number=plan.building_number,
        apartment_number=plan.apartment_number or "",
        severity=TicketSeverity.LOW,
        priority=TicketPriority.LOW,
        severity_floor=TicketSeverity.LOW,
        classification_source="preventive_plan",
        status=TicketStatus.NEW,
        customer_id=owner_id,
        source="preventive",
        preventive_plan_id=plan.id,
        preventive_occurrence_id=occurrence.id,
        rules_category=plan.maintenance_type,
    )
    ml = ml_classify(description)
    if ml:
        ticket.ml_category = ml["category"]
        ticket.ml_category_ar = ml["category_ar"]
        ticket.ml_confidence = ml["confidence"]
        ticket.ml_low_confidence = ml["low_confidence"]
        ticket.ml_model_version = ml["model_version"]
    created_base = _now()
    ticket.created_at = created_base
    sla_service.apply_sla_deadlines(ticket, created_base)
    db.add(ticket)
    db.flush()
    occurrence.ticket_id = ticket.id
    plan.last_generated_at = created_base

    record_history(
        db, ticket, TicketEventType.CREATED, actor_id=actor_id,
        from_status=None, to_status=TicketStatus.NEW,
        details=f"أُنشئ تلقائيًا من خطة الصيانة الدورية «{plan.title}»",
    )

    # Preferred technician first when eligible; else normal matching.
    assignment = None
    if plan.preferred_technician_id:
        tech = db.get(User, plan.preferred_technician_id)
        open_count = (
            db.query(Ticket)
            .filter(
                Ticket.technician_id == plan.preferred_technician_id,
                Ticket.status.in_(
                    [TicketStatus.ASSIGNED, TicketStatus.ACCEPTED,
                     TicketStatus.IN_PROGRESS]
                ),
            )
            .count()
        )
        if tech is not None and not match_blockers(
            tech, ticket, open_count=open_count
        ):
            assignment = assign_specific_technician_in_transaction(
                db, ticket, tech, actor_id or owner_id,
                "الفني المفضل في خطة الصيانة الدورية",
            )
    if assignment is None:
        assignment = assign_ticket_in_transaction(
            db, ticket, actor_id=actor_id, notify_customer=False
        )
    if assignment is None:
        record_history(
            db, ticket, TicketEventType.WAITING_ASSIGNMENT,
            actor_id=actor_id, from_status=TicketStatus.NEW,
            to_status=TicketStatus.NEW,
            details=ticket.waiting_reason
            or "بلاغ صيانة دورية بانتظار فني مؤهل",
        )
    if plan.customer_id:
        notification_service.notify(
            db, plan.customer_id, NotificationType.PREVENTIVE_VISIT,
            "زيارة صيانة دورية مجدولة",
            f"أُنشئ بلاغ الصيانة الدورية رقم {ticket.id} «{plan.title}» "
            "لوحدتك، ويمكنك متابعته من بلاغاتك.",
            ticket_id=ticket.id,
        )
    notification_service.notify_admins(
        db, NotificationType.TICKET_CREATED,
        "بلاغ صيانة دورية مستحق",
        f"أُنشئ بلاغ الصيانة الدورية رقم {ticket.id} من خطة "
        f"«{plan.title}» (مبنى {plan.building_number}).",
        ticket_id=ticket.id,
    )
    record_audit(
        db, actor_id=actor_id, action="preventive_ticket_generated",
        entity_type="preventive_plan", entity_id=plan.id,
        after={"ticket_id": ticket.id, "due_at": str(due)},
    )
    return occurrence, True


def generate_now(
    db: Session, plan_id: int, admin_id: int
) -> dict:
    with write_transaction(db):
        plan = _get_plan(db, plan_id)
        if not plan.is_active:
            raise ServiceError(409, "الخطة موقوفة؛ فعّلها قبل إنشاء بلاغ")
        occurrence, created = _generate_in_transaction(db, plan, admin_id)
        result = {
            "ticket_id": occurrence.ticket_id,
            "occurrence_id": occurrence.id,
            "generated": created,
        }
    return result


def run_due_check(db: Session, actor_id: int | None = None) -> int:
    """Opportunistic generation for every active due plan."""
    now = _now()
    with write_transaction(db):
        plans = (
            db.query(PreventivePlan)
            .filter(
                PreventivePlan.is_active.is_(True),
                PreventivePlan.deleted_at.is_(None),
                PreventivePlan.next_due_at <= now,
            )
            .all()
        )
        generated = 0
        for plan in plans:
            _, created = _generate_in_transaction(db, plan, actor_id)
            generated += 1 if created else 0
    return generated


def list_plans(db: Session, admin_id: int | None = None) -> dict:
    """Admin list; reading it also generates due tickets (documented
    opportunistic scheduling, no serverless cron)."""
    run_due_check(db, actor_id=admin_id)
    plans = (
        _plans_query(db)
        .filter(PreventivePlan.deleted_at.is_(None))
        .order_by(PreventivePlan.next_due_at.asc())
        .all()
    )
    dicts = [plan_to_dict(p) for p in plans]
    return {
        "plans": dicts,
        "due_count": sum(1 for d in dicts if d["due_state"] == "due"),
        "overdue_count": sum(
            1 for d in dicts if d["due_state"] == "overdue"
        ),
    }


def upcoming_for_user(db: Session, user: User) -> dict:
    """Customer: plans linked to them or their unit. Technician:
    plans preferring them. Admin: all active upcoming."""
    query = _plans_query(db).filter(
        PreventivePlan.deleted_at.is_(None),
        PreventivePlan.is_active.is_(True),
    )
    plans = query.order_by(PreventivePlan.next_due_at.asc()).all()
    if user.role == UserRole.CUSTOMER:
        plans = [
            p for p in plans
            if p.customer_id == user.id
            or (
                user.building_number
                and p.building_number == user.building_number
                and (
                    p.apartment_number is None
                    or p.apartment_number == user.apartment_number
                )
            )
        ]
    elif user.role == UserRole.TECHNICIAN:
        plans = [p for p in plans if p.preferred_technician_id == user.id]
    return {"plans": [plan_to_dict(p) for p in plans]}


def list_occurrences(db: Session, plan_id: int) -> list[dict]:
    plan = _get_plan(db, plan_id)
    return [
        {
            "id": o.id,
            "plan_id": o.plan_id,
            "due_at": _aware(o.due_at),
            "ticket_id": o.ticket_id,
            "status": o.status.value
            if hasattr(o.status, "value") else str(o.status),
            "skip_reason": o.skip_reason,
            "generated_at": _aware(o.generated_at),
            "completed_at": _aware(o.completed_at),
        }
        for o in plan.occurrences
    ]


def _clear_customer_confirmation(plan: PreventivePlan) -> None:
    """Confirmation/reschedule state belongs to one cycle only."""
    plan.customer_confirmed_at = None
    plan.customer_reschedule_at = None
    plan.customer_reschedule_note = None
    plan.customer_reschedule_requested_at = None


def _advance_plan(plan: PreventivePlan, from_due: datetime) -> None:
    """Move next due past the finished cycle; collapse missed cycles
    so a long-neglected plan does not spam catch-up tickets."""
    nxt = advance_due(plan, _aware(from_due))
    now = _now()
    guard = 0
    while nxt <= now and guard < 120:
        nxt = advance_due(plan, nxt)
        guard += 1
    plan.next_due_at = nxt
    _clear_customer_confirmation(plan)


def on_ticket_completed(db: Session, ticket: Ticket) -> None:
    """Called inside complete_ticket's transaction."""
    occurrence = db.get(PreventiveOccurrence, ticket.preventive_occurrence_id)
    if occurrence is None or occurrence.status == OccurrenceStatus.COMPLETED:
        return
    occurrence.status = OccurrenceStatus.COMPLETED
    occurrence.completed_at = _now()
    plan = db.get(PreventivePlan, occurrence.plan_id)
    if plan is not None and plan.deleted_at is None:
        _advance_plan(plan, occurrence.due_at)
        record_audit(
            db, actor_id=ticket.technician_id,
            action="preventive_cycle_completed",
            entity_type="preventive_plan", entity_id=plan.id,
            after={"ticket_id": ticket.id,
                   "next_due_at": str(plan.next_due_at)},
        )


def skip_cycle(
    db: Session, plan_id: int, admin_id: int, reason: str
) -> PreventivePlan:
    with write_transaction(db):
        plan = _get_plan(db, plan_id)
        due = _aware(plan.next_due_at)
        occurrence = (
            db.query(PreventiveOccurrence)
            .filter(
                PreventiveOccurrence.plan_id == plan.id,
                PreventiveOccurrence.due_at == due,
            )
            .first()
        )
        if occurrence is not None and occurrence.ticket_id:
            ticket = db.get(Ticket, occurrence.ticket_id)
            if ticket is not None and ticket.status not in (
                TicketStatus.COMPLETED, TicketStatus.CANCELLED
            ):
                raise ServiceError(
                    409,
                    "لهذه الدورة بلاغ مفتوح؛ أنهِه أو ألغِه قبل التخطي",
                )
        if occurrence is None:
            occurrence = PreventiveOccurrence(
                plan_id=plan.id, due_at=due,
                status=OccurrenceStatus.SKIPPED, skip_reason=reason,
            )
            db.add(occurrence)
        else:
            occurrence.status = OccurrenceStatus.SKIPPED
            occurrence.skip_reason = reason
        _advance_plan(plan, due)
        db.flush()
        record_audit(
            db, actor_id=admin_id, action="preventive_cycle_skipped",
            entity_type="preventive_plan", entity_id=plan.id,
            reason=reason,
            after={"next_due_at": str(plan.next_due_at)},
        )
    return _get_plan(db, plan_id)


def postpone_cycle(
    db: Session, plan_id: int, admin_id: int,
    next_due_at: datetime, reason: str,
) -> PreventivePlan:
    with write_transaction(db):
        plan = _get_plan(db, plan_id)
        due = _aware(plan.next_due_at)
        occurrence = (
            db.query(PreventiveOccurrence)
            .filter(
                PreventiveOccurrence.plan_id == plan.id,
                PreventiveOccurrence.due_at == due,
            )
            .first()
        )
        if occurrence is not None and occurrence.ticket_id:
            ticket = db.get(Ticket, occurrence.ticket_id)
            if ticket is not None and ticket.status not in (
                TicketStatus.COMPLETED, TicketStatus.CANCELLED
            ):
                raise ServiceError(
                    409, "لهذه الدورة بلاغ مفتوح؛ لا يمكن تأجيلها"
                )
        if occurrence is None:
            db.add(PreventiveOccurrence(
                plan_id=plan.id, due_at=due,
                status=OccurrenceStatus.POSTPONED, skip_reason=reason,
            ))
        else:
            occurrence.status = OccurrenceStatus.POSTPONED
            occurrence.skip_reason = reason
        plan.next_due_at = _aware(next_due_at)
        _clear_customer_confirmation(plan)
        db.flush()
        record_audit(
            db, actor_id=admin_id, action="preventive_cycle_postponed",
            entity_type="preventive_plan", entity_id=plan.id,
            reason=reason,
            before={"next_due_at": str(due)},
            after={"next_due_at": str(plan.next_due_at)},
        )
    return _get_plan(db, plan_id)


def set_active(
    db: Session, plan_id: int, admin_id: int, active: bool
) -> PreventivePlan:
    with write_transaction(db):
        plan = _get_plan(db, plan_id)
        plan.is_active = active
        db.flush()
        record_audit(
            db, actor_id=admin_id,
            action="preventive_plan_resumed" if active
            else "preventive_plan_paused",
            entity_type="preventive_plan", entity_id=plan.id,
        )
    return _get_plan(db, plan_id)


def delete_plan(db: Session, plan_id: int, admin_id: int) -> None:
    with write_transaction(db):
        plan = _get_plan(db, plan_id)
        plan.deleted_at = _now()
        plan.is_active = False
        db.flush()
        record_audit(
            db, actor_id=admin_id, action="preventive_plan_deleted",
            entity_type="preventive_plan", entity_id=plan.id,
        )


# ---------------------------------------------------------------------------
# Customer preventive visits (customer smoothness)
#
# Visibility is deliberately strict: a plan is the customer's only when
# it is linked to them (customer_id) or matches both their building
# AND apartment. Whole-building plans (apartment null) without a
# customer link are NOT shown here, even if the building matches.
# ---------------------------------------------------------------------------

def _customer_visible(plan: PreventivePlan, customer: User) -> bool:
    if plan.deleted_at is not None or not plan.is_active:
        return False
    if plan.customer_id == customer.id:
        return True
    return bool(
        customer.building_number
        and customer.apartment_number
        and plan.building_number == customer.building_number
        and plan.apartment_number == customer.apartment_number
    )


def _visit_to_dict(plan: PreventivePlan) -> dict:
    data = plan_to_dict(plan)
    due = _aware(plan.next_due_at)
    current = next(
        (o for o in (plan.occurrences or [])
         if _aware(o.due_at) == due),
        None,
    )
    data.update({
        "plan_id": plan.id,
        "type": plan.maintenance_type,
        "building": plan.building_number,
        "apartment": plan.apartment_number,
        "technician_name": data["preferred_technician_name"],
        "occurrence_id": current.id if current else None,
        "occurrence_status": (
            current.status.value
            if current is not None and hasattr(current.status, "value")
            else (str(current.status) if current is not None else "scheduled")
        ),
        "ticket_id": current.ticket_id if current else None,
        # Alias naming the requested time explicitly.
        "customer_reschedule_preferred_at": data["customer_reschedule_at"],
    })
    return data


def customer_visits(db: Session, customer: User) -> list[dict]:
    plans = (
        _plans_query(db)
        .filter(
            PreventivePlan.deleted_at.is_(None),
            PreventivePlan.is_active.is_(True),
        )
        .order_by(PreventivePlan.next_due_at.asc())
        .all()
    )
    return [
        _visit_to_dict(plan) for plan in plans
        if _customer_visible(plan, customer)
    ]


def _get_customer_plan(
    db: Session, customer: User, plan_id: int
) -> PreventivePlan:
    plan = _plans_query(db).filter(PreventivePlan.id == plan_id).first()
    if plan is None or not _customer_visible(plan, customer):
        raise ServiceError(404, "زيارة الصيانة الدورية غير موجودة")
    return plan


def confirm_customer_visit(
    db: Session, customer: User, plan_id: int
) -> dict:
    """Confirm the upcoming visit. Idempotent: confirming again keeps
    the first confirmation time and does not re-notify admins."""
    with write_transaction(db):
        actor = db.get(User, customer.id)
        plan = _get_customer_plan(db, actor, plan_id)
        if plan.customer_confirmed_at is None:
            plan.customer_confirmed_at = _now()
            db.flush()
            record_audit(
                db, actor_id=actor.id,
                action="preventive_visit_confirmed",
                entity_type="preventive_plan", entity_id=plan.id,
                after={"next_due_at": str(plan.next_due_at)},
            )
            notification_service.notify_admins(
                db, NotificationType.PREVENTIVE_VISIT,
                "أكّد العميل زيارة صيانة دورية",
                f"أكّد العميل {actor.full_name} زيارة «{plan.title}» "
                f"المجدولة في {_aware(plan.next_due_at):%Y-%m-%d %H:%M UTC} "
                f"(مبنى {plan.building_number}"
                + (f" شقة {plan.apartment_number}" if plan.apartment_number else "")
                + ").",
            )
        result_id = plan.id
    plan = _plans_query(db).filter(PreventivePlan.id == result_id).first()
    return _visit_to_dict(plan)


def request_customer_visit_reschedule(
    db: Session, customer: User, plan_id: int,
    preferred_at: datetime, note: str | None,
) -> dict:
    """Store a reschedule request for the admin to decide. This never
    changes the plan's next_due_at by itself."""
    from app.services.ticket_service import validate_preferred_visit_at

    preferred = validate_preferred_visit_at(preferred_at)
    note = (note or "").strip() or None
    with write_transaction(db):
        actor = db.get(User, customer.id)
        plan = _get_customer_plan(db, actor, plan_id)
        before = {
            "next_due_at": str(plan.next_due_at),
            "customer_reschedule_at": str(plan.customer_reschedule_at),
        }
        plan.customer_reschedule_at = preferred
        plan.customer_reschedule_note = note
        plan.customer_reschedule_requested_at = _now()
        # A reschedule request supersedes an earlier confirmation.
        plan.customer_confirmed_at = None
        db.flush()
        record_audit(
            db, actor_id=actor.id,
            action="preventive_visit_reschedule_requested",
            entity_type="preventive_plan", entity_id=plan.id,
            before=before,
            after={
                "next_due_at": str(plan.next_due_at),
                "customer_reschedule_at": str(preferred),
                "note": note,
            },
        )
        when_text = preferred.strftime("%Y-%m-%d %H:%M UTC")
        notification_service.notify_admins(
            db, NotificationType.PREVENTIVE_VISIT,
            "طلب إعادة جدولة زيارة دورية",
            f"طلب العميل {actor.full_name} إعادة جدولة زيارة "
            f"«{plan.title}» إلى {when_text}؛ موعد الخطة الحالي لم "
            "يتغير وبانتظار قرار الإدارة."
            + (f" ملاحظة: {note}" if note else ""),
        )
        result_id = plan.id
    plan = _plans_query(db).filter(PreventivePlan.id == result_id).first()
    return _visit_to_dict(plan)


def _ics_escape(text: str) -> str:
    return (
        (text or "")
        .replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
    )


def _ics_fold(line: str) -> str:
    """Fold at 73 octets without splitting a UTF-8 character."""
    raw = line.encode("utf-8")
    if len(raw) <= 73:
        return line
    parts, current = [], b""
    for char in line:
        encoded = char.encode("utf-8")
        if len(current) + len(encoded) > 73:
            parts.append(current.decode("utf-8"))
            current = b" " + encoded
        else:
            current += encoded
    parts.append(current.decode("utf-8"))
    return "\r\n".join(parts)


def customer_visit_ics(
    db: Session, customer: User, plan_id: int
) -> tuple[str, str]:
    """(filename, iCalendar text) for the upcoming visit."""
    plan = _get_customer_plan(db, customer, plan_id)
    due = _aware(plan.next_due_at).astimezone(timezone.utc)
    fmt = "%Y%m%dT%H%M%SZ"
    location = f"مبنى {plan.building_number}" + (
        f" شقة {plan.apartment_number}" if plan.apartment_number else ""
    )
    description = f"زيارة صيانة دورية: {plan.title} ({plan.maintenance_type})"
    if plan.checklist:
        description += f"\nقائمة الفحص: {plan.checklist}"
    if plan.preferred_technician:
        description += f"\nالفني: {plan.preferred_technician.full_name}"
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Smart Maintenance Center//Preventive Visit//AR",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "BEGIN:VEVENT",
        f"UID:preventive-plan-{plan.id}-{due.strftime(fmt)}"
        "@smart-maintenance-center",
        f"DTSTAMP:{_now().strftime(fmt)}",
        f"DTSTART:{due.strftime(fmt)}",
        f"DTEND:{(due + timedelta(hours=1)).strftime(fmt)}",
        f"SUMMARY:{_ics_escape('صيانة دورية: ' + plan.title)}",
        f"DESCRIPTION:{_ics_escape(description)}",
        f"LOCATION:{_ics_escape(location)}",
        "END:VEVENT",
        "END:VCALENDAR",
    ]
    content = "\r\n".join(_ics_fold(line) for line in lines) + "\r\n"
    return f"preventive-visit-{plan.id}.ics", content
