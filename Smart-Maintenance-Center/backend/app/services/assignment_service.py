"""Automatic ticket assignment with technician matching (Phase 3).

Matching ladder (documented in README):
- Hard eligibility: active technician, not on leave, not previously
  rejected/withdrew from this ticket, under the admin-set open-ticket
  cap (when set). Busy technicians stay eligible but rank after
  available ones.
- Ranking among eligible: in-schedule first, then specialty match
  (specialist before generalist before mismatched specialty), then
  zone/building match, then available before busy, then fewest open
  tickets, then fair rotation (longest since last assignment), then id.
- Fallback: urgent/high priority tickets always take the best eligible
  technician even on specialty/zone/schedule mismatch, so they never
  wait forever for a perfect match. Normal/low tickets wait instead
  when nobody matches specialty (or generalist) + zone + schedule,
  and ``ticket.waiting_reason`` records exactly why for the admin.
- Critical tickets never reach here: they bypass auto-assignment to
  the admin (safety rule, unchanged).

Every attempt creates a new ``TicketAssignment`` row; previous rows are
closed, never deleted. A partial unique index guarantees at most one
active assignment per ticket. ``assign_ticket_in_transaction`` assumes
the caller holds the write lock (see ``transactions.write_transaction``).
"""

from datetime import datetime, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.notification import NotificationType
from app.models.ticket import Ticket, TicketPriority, TicketStatus
from app.models.ticket_assignment import AssignmentStatus, TicketAssignment
from app.models.ticket_history import TicketEventType
from app.models.user import TechnicianAvailability, User, UserRole
from app.services import notification_service, technician_profile
from app.services.history_service import record_history
from app.services.transactions import write_transaction

OPEN_TICKET_STATUSES = [
    TicketStatus.ASSIGNED,
    TicketStatus.ACCEPTED,
    TicketStatus.IN_PROGRESS,
]

ACTIVE_ASSIGNMENT_STATUSES = [
    AssignmentStatus.PENDING,
    AssignmentStatus.ACCEPTED,
]

REFUSED_ASSIGNMENT_STATUSES = [
    AssignmentStatus.REJECTED,
    AssignmentStatus.WITHDRAWN,
]

# Priorities that fall back to any eligible technician instead of waiting.
_FALLBACK_PRIORITIES = {TicketPriority.URGENT, TicketPriority.HIGH}


def refused_technician_ids(db: Session, ticket_id: int) -> set[int]:
    rows = (
        db.query(TicketAssignment.technician_id)
        .filter(
            TicketAssignment.ticket_id == ticket_id,
            TicketAssignment.status.in_(REFUSED_ASSIGNMENT_STATUSES),
        )
        .all()
    )
    return {technician_id for (technician_id,) in rows}


def _workloads(db: Session) -> dict[int, int]:
    rows = (
        db.query(Ticket.technician_id, func.count(Ticket.id))
        .filter(
            Ticket.technician_id.isnot(None),
            Ticket.status.in_(OPEN_TICKET_STATUSES),
        )
        .group_by(Ticket.technician_id)
        .all()
    )
    return {technician_id: count for technician_id, count in rows}


def _last_assignments(db: Session) -> dict[int, tuple]:
    rows = (
        db.query(
            TicketAssignment.technician_id,
            func.max(TicketAssignment.assigned_at),
            func.max(TicketAssignment.id),
        )
        .group_by(TicketAssignment.technician_id)
        .all()
    )
    return {tid: (at, aid) for tid, at, aid in rows}


def match_blockers(
    technician: User,
    ticket: Ticket,
    *,
    open_count: int,
    moment: datetime | None = None,
) -> list[str]:
    """Arabic reasons this technician is not a clean match (empty = clean).
    Used for waiting reasons and manual-override warnings."""
    blockers: list[str] = []
    if not technician.is_active:
        blockers.append("الحساب معطّل")
    availability = technician_profile.availability_of(technician)
    if availability == TechnicianAvailability.ON_LEAVE:
        blockers.append("في إجازة")
    if not technician_profile.specialty_matches(
        technician, ticket.maintenance_type
    ):
        blockers.append(
            f"التخصص لا يشمل «{ticket.maintenance_type}»"
        )
    if not technician_profile.zone_matches(technician, ticket.building_number):
        blockers.append(
            f"المنطقة لا تغطي المبنى «{ticket.building_number}»"
        )
    if not technician_profile.within_schedule(technician, moment):
        blockers.append("خارج أيام/ساعات الدوام الآن")
    if (
        technician.max_open_tickets is not None
        and open_count >= technician.max_open_tickets
    ):
        blockers.append(
            f"بلغ الحد الأقصى للبلاغات المفتوحة ({technician.max_open_tickets})"
        )
    return blockers


def _hard_eligible(
    technician: User, open_count: int
) -> bool:
    if not technician.is_active:
        return False
    if (
        technician_profile.availability_of(technician)
        == TechnicianAvailability.ON_LEAVE
    ):
        return False
    if (
        technician.max_open_tickets is not None
        and open_count >= technician.max_open_tickets
    ):
        return False
    return True


def _clean_match(
    technician: User, ticket: Ticket, moment: datetime | None
) -> bool:
    return (
        technician_profile.specialty_matches(
            technician, ticket.maintenance_type
        )
        and technician_profile.zone_matches(
            technician, ticket.building_number
        )
        and technician_profile.within_schedule(technician, moment)
    )


def choose_technician(
    db: Session,
    excluded_ids: set[int] | None = None,
    ticket: Ticket | None = None,
    moment: datetime | None = None,
) -> tuple[User | None, str | None]:
    """Pick the best technician for ``ticket``.

    Returns ``(technician, None)`` or ``(None, waiting_reason_ar)``.
    Without a ticket (legacy callers) it ranks by load/rotation only.
    """
    excluded_ids = excluded_ids or set()
    moment = moment or datetime.now(timezone.utc)
    technicians = (
        db.query(User)
        .filter(User.role == UserRole.TECHNICIAN)
        .all()
    )
    technicians = [t for t in technicians if t.id not in excluded_ids]
    if not technicians:
        return None, "لا يوجد فنيون مسجلون غير مستبعدين من هذا البلاغ"

    workloads = _workloads(db)
    eligible = [
        t for t in technicians
        if _hard_eligible(t, workloads.get(t.id, 0))
    ]
    if not eligible:
        reasons: list[str] = []
        if all(not t.is_active for t in technicians):
            reasons.append("كل حسابات الفنيين معطّلة")
        if any(
            technician_profile.availability_of(t)
            == TechnicianAvailability.ON_LEAVE
            for t in technicians
        ):
            reasons.append("الفنيون المتاحون في إجازة")
        if any(
            t.max_open_tickets is not None
            and workloads.get(t.id, 0) >= t.max_open_tickets
            for t in technicians
        ):
            reasons.append("الفنيون بلغوا الحد الأقصى للبلاغات المفتوحة")
        detail = "؛ ".join(reasons) or "لا يوجد فني مؤهل حاليًا"
        return None, f"بانتظار الإسناد: {detail}"

    candidates = eligible
    if ticket is not None:
        clean = [t for t in eligible if _clean_match(t, ticket, moment)]
        if clean:
            candidates = clean
        elif ticket.priority not in _FALLBACK_PRIORITIES:
            # Normal/low: wait for a real match, say exactly why.
            counts = {
                "specialty": 0, "zone": 0, "schedule": 0,
            }
            for tech in eligible:
                if not technician_profile.specialty_matches(
                    tech, ticket.maintenance_type
                ):
                    counts["specialty"] += 1
                if not technician_profile.zone_matches(
                    tech, ticket.building_number
                ):
                    counts["zone"] += 1
                if not technician_profile.within_schedule(tech, moment):
                    counts["schedule"] += 1
            parts = []
            if counts["specialty"]:
                parts.append(
                    f"لا فني متخصص في «{ticket.maintenance_type}» متاح "
                    f"({counts['specialty']} خارج التخصص)"
                )
            if counts["zone"]:
                parts.append(
                    f"لا فني يغطي المبنى «{ticket.building_number}» "
                    f"({counts['zone']} خارج المنطقة)"
                )
            if counts["schedule"]:
                parts.append(
                    f"الفنيون خارج الدوام الآن ({counts['schedule']})"
                )
            detail = "؛ ".join(parts) or "لا يوجد تطابق كامل حاليًا"
            return None, (
                f"بانتظار الإسناد: {detail}. "
                "يمكن للمدير الإسناد يدويًا لفني بعينه مع ذكر السبب."
            )
        # Urgent/high with no clean match: fall back to best eligible.

    last_assignments = _last_assignments(db)

    def sort_key(technician: User):
        last = last_assignments.get(technician.id)
        if ticket is not None:
            if technician_profile.is_specialist(
                technician, ticket.maintenance_type
            ):
                specialty_rank = 0
            elif technician_profile.specialty_matches(
                technician, ticket.maintenance_type
            ):
                specialty_rank = 1  # generalist
            else:
                specialty_rank = 2
            schedule_rank = (
                0
                if technician_profile.within_schedule(technician, moment)
                else 1
            )
            zone_rank = (
                0
                if technician_profile.zone_matches(
                    technician, ticket.building_number
                )
                else 1
            )
        else:
            specialty_rank = schedule_rank = zone_rank = 0
        busy_rank = (
            1
            if technician_profile.availability_of(technician)
            == TechnicianAvailability.BUSY
            else 0
        )
        return (
            schedule_rank,
            specialty_rank,
            zone_rank,
            busy_rank,
            workloads.get(technician.id, 0),
            last is not None,
            last[0].timestamp() if last and last[0] is not None else 0,
            last[1] if last else 0,
            technician.id,
        )

    return min(candidates, key=sort_key), None


def _create_assignment(
    db: Session,
    ticket: Ticket,
    technician: User,
    actor_id: int | None,
    *,
    notify_customer: bool,
    history_details: str,
) -> TicketAssignment:
    assignment = TicketAssignment(
        ticket_id=ticket.id,
        technician_id=technician.id,
        status=AssignmentStatus.PENDING,
    )
    db.add(assignment)
    db.flush()
    previous_status = ticket.status
    ticket.technician_id = technician.id
    ticket.status = TicketStatus.ASSIGNED
    ticket.waiting_reason = None
    db.flush()
    record_history(
        db,
        ticket,
        TicketEventType.ASSIGNED,
        actor_id=actor_id,
        from_status=previous_status,
        to_status=TicketStatus.ASSIGNED,
        details=history_details,
    )
    notification_service.notify(
        db,
        technician.id,
        NotificationType.TICKET_ASSIGNED,
        "بلاغ جديد مسند إليك",
        f"تم إسناد البلاغ رقم {ticket.id} «{ticket.title}» إليك، "
        "يرجى مراجعته وقبوله أو رفضه مع ذكر السبب.",
        ticket_id=ticket.id,
    )
    if notify_customer:
        notification_service.notify(
            db,
            ticket.customer_id,
            NotificationType.TICKET_ASSIGNED,
            "تم إسناد بلاغك إلى فني",
            f"تم إسناد بلاغك رقم {ticket.id} «{ticket.title}» إلى الفني "
            f"{technician.full_name} وهو بانتظار قبوله.",
            ticket_id=ticket.id,
        )
    return assignment


def assign_ticket_in_transaction(
    db: Session,
    ticket: Ticket,
    actor_id: int | None = None,
    excluded_ids: set[int] | None = None,
    notify_customer: bool = True,
) -> TicketAssignment | None:
    """Assign ``ticket`` (status NEW, no technician) inside the caller's
    write transaction. Returns ``None`` when no eligible technician
    exists, leaving the ticket waiting with ``waiting_reason`` set."""
    if ticket.status != TicketStatus.NEW or ticket.technician_id is not None:
        return None
    excluded = refused_technician_ids(db, ticket.id)
    if excluded_ids:
        excluded |= excluded_ids
    technician, waiting_reason = choose_technician(db, excluded, ticket=ticket)
    if technician is None:
        ticket.waiting_reason = waiting_reason
        db.flush()
        return None
    return _create_assignment(
        db, ticket, technician, actor_id,
        notify_customer=notify_customer,
        history_details=f"تم إسناد البلاغ إلى الفني {technician.full_name}",
    )


def assign_specific_technician_in_transaction(
    db: Session,
    ticket: Ticket,
    technician: User,
    actor_id: int,
    reason: str,
) -> TicketAssignment:
    """Admin override: assign a named technician (caller validated
    warnings/confirmation and owns the transaction + audit)."""
    return _create_assignment(
        db, ticket, technician, actor_id,
        notify_customer=True,
        history_details=(
            f"أسندت الإدارة البلاغ يدويًا إلى الفني {technician.full_name}. "
            f"السبب: {reason}"
        ),
    )


def assign_ticket(db: Session, ticket: Ticket) -> TicketAssignment | None:
    """Standalone assignment wrapper taking the write lock itself."""
    ticket_id = ticket.id
    with write_transaction(db):
        current_ticket = db.get(Ticket, ticket_id)
        if (
            current_ticket is None
            or current_ticket.status != TicketStatus.NEW
            or current_ticket.technician_id is not None
        ):
            return None
        assignment = assign_ticket_in_transaction(db, current_ticket)
        assignment_id = assignment.id if assignment is not None else None
    if assignment_id is None:
        return None
    return db.get(TicketAssignment, assignment_id)
