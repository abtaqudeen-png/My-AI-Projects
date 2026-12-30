"""Ticket lifecycle service.

Every mutation runs inside ``write_transaction`` (SQLite ``BEGIN IMMEDIATE``)
so status checks, assignment changes, history rows and notifications commit
or roll back together. In particular reject/withdraw + automatic reassignment
is a single atomic transaction, and concurrent mutations of the same ticket
serialize: the second one re-reads the committed state and fails with 409
instead of corrupting the lifecycle.

Visibility rules (enforced here, not in the frontend):
- admin: every ticket;
- customer: only tickets they created;
- technician: only tickets currently assigned to them.
Invisible tickets are reported as 404 so existence is not leaked.
"""

from datetime import datetime, timedelta, timezone

from sqlalchemy import case, or_
from sqlalchemy.orm import Session, joinedload

from app.ai.classifier import classify as ml_classify
from app.core.config import settings
from app.models.notification import NotificationType
from app.models.ticket import (
    Ticket,
    TicketPriority,
    TicketSeverity,
    TicketStatus,
)
from app.models.ticket_assignment import AssignmentStatus, TicketAssignment
from app.models.ticket_history import TicketEventType, TicketHistory
from app.models.ticket_rating import TicketRating
from app.models.user import User, UserRole
from app.schemas.ticket import TicketCreate
from app.services import emergency_service, notification_service, sla_service
from app.services.audit_service import record_audit
from app.services.analysis_service import (
    AnalysisResult,
    analyze_description,
    merge_analyses,
)
from app.services import technician_profile
from app.services.assignment_service import (
    ACTIVE_ASSIGNMENT_STATUSES,
    OPEN_TICKET_STATUSES,
    assign_specific_technician_in_transaction,
    assign_ticket_in_transaction,
    match_blockers,
    refused_technician_ids,
)
from app.services.errors import ServiceError
from app.services.history_service import record_history
from app.services.transactions import write_transaction

NOT_FOUND = "البلاغ غير موجود"


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------------------
# Read helpers / visibility
# ---------------------------------------------------------------------------

def _visible_query(db: Session, user: User):
    query = db.query(Ticket).options(
        joinedload(Ticket.customer),
        joinedload(Ticket.technician),
    )
    if user.role == UserRole.ADMIN:
        return query
    if user.role == UserRole.CUSTOMER:
        return query.filter(Ticket.customer_id == user.id)
    return query.filter(Ticket.technician_id == user.id)


def list_tickets(
    db: Session,
    user: User,
    status: TicketStatus | None = None,
    limit: int = 50,
    offset: int = 0,
    *,
    severity: TicketSeverity | None = None,
    priority: TicketPriority | None = None,
    maintenance_type: str | None = None,
    technician_id: int | None = None,
    building_number: str | None = None,
    apartment_number: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    critical_only: bool = False,
    overdue_only: bool = False,
    search: str | None = None,
    sort: str = "newest",
) -> list[Ticket]:
    """Visibility-scoped list. Advanced filters apply within the
    caller's visibility (admin sees all; customer/technician isolation
    is unchanged). ``sort="urgency"`` puts critical, then overdue,
    then highest priority / nearest resolution deadline first;
    ``sort="priority"`` orders by priority (urgent first), then
    severity, then nearest resolution deadline."""
    query = _visible_query(db, user)
    if status is not None:
        query = query.filter(Ticket.status == status)
    if severity is not None:
        query = query.filter(Ticket.severity == severity)
    if priority is not None:
        query = query.filter(Ticket.priority == priority)
    if maintenance_type:
        query = query.filter(Ticket.maintenance_type == maintenance_type)
    if technician_id is not None:
        query = query.filter(Ticket.technician_id == technician_id)
    if building_number:
        query = query.filter(Ticket.building_number == building_number)
    if apartment_number:
        query = query.filter(Ticket.apartment_number == apartment_number)
    if date_from is not None:
        query = query.filter(Ticket.created_at >= date_from)
    if date_to is not None:
        query = query.filter(Ticket.created_at <= date_to)
    if critical_only:
        query = query.filter(Ticket.severity == TicketSeverity.CRITICAL)
    if overdue_only:
        now = _now()
        query = query.filter(
            Ticket.status.in_(sla_service.OPEN_STATUSES),
            or_(
                Ticket.resolution_due_at < now,
                (Ticket.responded_at.is_(None))
                & (Ticket.response_due_at < now),
            ),
        )
    if search:
        term = search.strip()
        like = f"%{term}%"
        conditions = [
            Ticket.title.ilike(like),
            Ticket.description.ilike(like),
            Ticket.maintenance_type.ilike(like),
            Ticket.building_number.ilike(like),
            Ticket.apartment_number.ilike(like),
        ]
        # The search box promises lookup by ticket number; a purely
        # numeric term (optionally written "#12") matches the id too.
        digits = term[1:] if term.startswith("#") else term
        if digits.isdigit():
            conditions.append(Ticket.id == int(digits))
        query = query.filter(or_(*conditions))
    if sort in ("urgency", "priority"):
        now = _now()
        severity_rank = case(
            (Ticket.severity == TicketSeverity.CRITICAL, 0),
            (Ticket.severity == TicketSeverity.HIGH, 1),
            (Ticket.severity == TicketSeverity.MEDIUM, 2),
            else_=3,
        )
        overdue_rank = case(
            (
                Ticket.status.in_(sla_service.OPEN_STATUSES)
                & (
                    (Ticket.resolution_due_at < now)
                    | (
                        Ticket.responded_at.is_(None)
                        & (Ticket.response_due_at < now)
                    )
                ),
                0,
            ),
            else_=1,
        )
        priority_rank = case(
            (Ticket.priority == TicketPriority.URGENT, 0),
            (Ticket.priority == TicketPriority.HIGH, 1),
            (Ticket.priority == TicketPriority.NORMAL, 2),
            else_=3,
        )
        if sort == "priority":
            query = query.order_by(
                priority_rank,
                severity_rank,
                Ticket.resolution_due_at.asc().nullslast(),
                Ticket.id.desc(),
            )
        else:
            query = query.order_by(
                severity_rank,
                overdue_rank,
                priority_rank,
                Ticket.resolution_due_at.asc().nullslast(),
                Ticket.id.desc(),
            )
    else:
        query = query.order_by(Ticket.id.desc())
    return query.offset(offset).limit(limit).all()


def get_visible_ticket(db: Session, user: User, ticket_id: int) -> Ticket:
    ticket = _visible_query(db, user).filter(Ticket.id == ticket_id).first()
    if ticket is None:
        raise ServiceError(404, NOT_FOUND)
    return ticket


def get_ticket_history(db: Session, user: User, ticket_id: int) -> list[TicketHistory]:
    get_visible_ticket(db, user, ticket_id)
    query = (
        db.query(TicketHistory)
        .options(joinedload(TicketHistory.actor))
        .filter(TicketHistory.ticket_id == ticket_id)
    )
    if user.role == UserRole.CUSTOMER:
        # Internal entries (internal notes) never reach the customer:
        # neither content nor existence.
        query = query.filter(TicketHistory.is_internal.is_(False))
    return query.order_by(TicketHistory.id.asc()).all()


def get_ticket_assignments(
    db: Session, user: User, ticket_id: int
) -> list[TicketAssignment]:
    """Assignment attempts: admin and the owning customer see all attempts;
    a technician sees only their own attempts on the ticket."""
    ticket = db.get(Ticket, ticket_id)
    if ticket is None:
        raise ServiceError(404, NOT_FOUND)

    query = (
        db.query(TicketAssignment)
        .options(joinedload(TicketAssignment.technician))
        .filter(TicketAssignment.ticket_id == ticket_id)
        .order_by(TicketAssignment.id.asc())
    )
    if user.role == UserRole.ADMIN:
        return query.all()
    if user.role == UserRole.CUSTOMER:
        if ticket.customer_id != user.id:
            raise ServiceError(404, NOT_FOUND)
        return query.all()
    # Technician: only their own attempts; no attempt means not visible.
    own = query.filter(TicketAssignment.technician_id == user.id).all()
    if not own:
        raise ServiceError(404, NOT_FOUND)
    return own


def _get_ticket_or_404(db: Session, ticket_id: int) -> Ticket:
    ticket = db.get(Ticket, ticket_id)
    if ticket is None:
        raise ServiceError(404, NOT_FOUND)
    return ticket


def _active_assignment(db: Session, ticket_id: int) -> TicketAssignment | None:
    return (
        db.query(TicketAssignment)
        .filter(
            TicketAssignment.ticket_id == ticket_id,
            TicketAssignment.status.in_(ACTIVE_ASSIGNMENT_STATUSES),
        )
        .order_by(TicketAssignment.id.desc())
        .first()
    )


def _require_current_technician(ticket: Ticket, technician_id: int) -> None:
    if ticket.technician_id != technician_id:
        raise ServiceError(404, NOT_FOUND)


def _close_assignment(
    assignment: TicketAssignment,
    status: AssignmentStatus,
    reason: str | None,
) -> None:
    now = _now()
    assignment.status = status
    if reason is not None:
        assignment.response_reason = reason
    if assignment.responded_at is None:
        assignment.responded_at = now
    assignment.closed_at = now


def _detach_technician(ticket: Ticket) -> None:
    ticket.technician_id = None
    ticket.arrival_at = None
    ticket.started_at = None
    ticket.status = TicketStatus.NEW


def _reassign_after_refusal(
    db: Session,
    ticket: Ticket,
    actor_id: int,
    refusal_label: str,
    reason: str,
) -> None:
    """After a reject/withdraw/admin-reassign, immediately try to assign the
    next eligible technician inside the same transaction."""
    assignment = assign_ticket_in_transaction(
        db, ticket, actor_id=actor_id, notify_customer=False
    )
    if assignment is not None:
        technician = db.get(User, assignment.technician_id)
        notification_service.notify(
            db,
            ticket.customer_id,
            NotificationType.TICKET_REASSIGNED,
            "أعيد إسناد بلاغك إلى فني آخر",
            f"{refusal_label} بلاغك رقم {ticket.id} «{ticket.title}» "
            f"(السبب: {reason})، وتم إسناده إلى الفني "
            f"{technician.full_name if technician else ''} وهو بانتظار قبوله.",
            ticket_id=ticket.id,
        )
    else:
        record_history(
            db,
            ticket,
            TicketEventType.WAITING_ASSIGNMENT,
            actor_id=actor_id,
            from_status=TicketStatus.NEW,
            to_status=TicketStatus.NEW,
            details=ticket.waiting_reason or "لا يوجد فني مؤهل متاح حاليًا؛ البلاغ بانتظار الإسناد",
        )
        notification_service.notify(
            db,
            ticket.customer_id,
            NotificationType.TICKET_WAITING,
            "بلاغك بانتظار الإسناد",
            f"{refusal_label} بلاغك رقم {ticket.id} «{ticket.title}» "
            f"(السبب: {reason})، ولا يوجد فني متاح حاليًا؛ "
            "سيُسند البلاغ تلقائيًا عند توفر فني مناسب.",
            ticket_id=ticket.id,
        )
        notification_service.notify_admins(
            db,
            NotificationType.TICKET_WAITING,
            "بلاغ بانتظار الإسناد",
            f"البلاغ رقم {ticket.id} «{ticket.title}» بانتظار الإسناد؛ "
            "لا يوجد فني مؤهل متاح حاليًا.",
            ticket_id=ticket.id,
        )


# ---------------------------------------------------------------------------
# Lifecycle mutations
# ---------------------------------------------------------------------------

def _summary(customer: User, analysis: AnalysisResult, emergency_id=None):
    # Experimental ML suggestion for display only. It never changes
    # type/severity/priority/safety (system rules decide those), and
    # classify() returns None on any failure instead of raising.
    ml = ml_classify(analysis.description)
    return {
        "description": analysis.description,
        "maintenance_type": analysis.maintenance_type,
        "severity": analysis.severity,
        "priority": analysis.priority,
        "fault_location": analysis.fault_location,
        "started_since": analysis.started_since,
        "building_number": customer.building_number,
        "apartment_number": customer.apartment_number,
        "is_emergency": analysis.is_emergency,
        "safety_instructions": analysis.safety_instructions,
        "emergency_id": emergency_id,
        "clarifying_question": analysis.clarifying_question,
        "engine": analysis.engine,
        "ml_category": ml["category"] if ml else None,
        "ml_category_ar": ml["category_ar"] if ml else None,
        "ml_confidence": ml["confidence"] if ml else None,
        "ml_low_confidence": ml["low_confidence"] if ml else None,
        "ml_model_version": ml["model_version"] if ml else None,
    }


def _require_customer(db: Session, customer_id: int) -> User:
    customer = db.get(User, customer_id)
    if customer is None or customer.role != UserRole.CUSTOMER:
        raise ServiceError(403, "إنشاء البلاغات متاح للعملاء فقط")
    return customer


def analyze_ticket(db: Session, customer_id: int, description: str) -> dict:
    """Review step: analyze and return the summary. Creates no ordinary
    ticket; a critical case is escalated immediately regardless."""
    customer = _require_customer(db, customer_id)
    analysis = analyze_description(description)
    event = emergency_service.escalate_if_critical(db, customer, analysis)
    return _summary(customer, analysis, event.id if event else None)


def converse_ticket(db: Session, customer_id: int, messages: list[str]) -> dict:
    """Guided rule-based conversation (honestly not AI).

    Extracts everything mentioned across the customer's messages,
    asks at most one clarifying question only when the type is still
    unknown, never repeats a question about known information, and
    returns the unified summary for confirmation. No ordinary ticket
    is created here; critical cases escalate immediately.
    """
    customer = _require_customer(db, customer_id)
    cleaned = [m.strip() for m in messages if m and m.strip()]
    if not cleaned:
        raise ServiceError(422, "اكتب وصف المشكلة أولًا")
    analysis = analyze_description(cleaned[0])
    for message in cleaned[1:]:
        analysis = merge_analyses(analysis, analyze_description(message))
    # The stored description is everything the customer said, in order.
    analysis.description = " ".join(cleaned)
    event = emergency_service.escalate_if_critical(db, customer, analysis)
    summary = _summary(customer, analysis, event.id if event else None)
    if analysis.is_emergency:
        reply = (
            "رصدنا حالة سلامة حرجة وصعّدناها فورًا إلى الإدارة. "
            "اتبع تعليمات السلامة المعروضة، ثم راجع الملخص واضغط "
            "«إرسال طلب الصيانة» لتأكيد الطلب."
        )
        ready = True
    elif analysis.needs_clarification:
        reply = analysis.clarifying_question
        ready = False
    else:
        reply = (
            "شكرًا، جمعنا المعلومات اللازمة. راجع ملخص الطلب بالأسفل، "
            "وإذا كان صحيحًا اضغط «إرسال طلب الصيانة»."
        )
        ready = True
    return {"reply": reply, "ready_to_confirm": ready, "summary": summary}


def _auto_title(analysis: AnalysisResult) -> str:
    title = f"طلب صيانة: {analysis.maintenance_type}"
    if analysis.fault_location:
        title += f" في {analysis.fault_location}"
    return title[:150]


# Small grace so a time picked moments ago in the UI is not rejected
# for clock/typing lag; anything older is a past time.
PREFERRED_VISIT_GRACE = timedelta(minutes=5)


def validate_preferred_visit_at(value):
    """Normalize a preferred visit time; future only (400 Arabic).

    Informational only: the result never feeds SLA, matching,
    severity or safety decisions.
    """
    if value is None:
        return None
    aware = value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    aware = aware.astimezone(timezone.utc)
    if aware < _now() - PREFERRED_VISIT_GRACE:
        raise ServiceError(
            400, "موعد الزيارة المفضل يجب أن يكون في المستقبل"
        )
    return aware


def create_ticket(db: Session, customer_id: int, data: TicketCreate) -> Ticket:
    """Create only after the customer reviewed the summary and confirmed.

    Type/severity/priority come from the analysis engine and the
    building/apartment from the authenticated customer's account --
    never from values sent by the client (the schema rejects them).
    Critical cases bypass normal technician assignment and stay with
    the escalated emergency path under admin attention.
    """
    if not data.confirmed:
        raise ServiceError(
            422, "راجع ملخص الطلب ثم أكّد الإرسال لإنشاء الطلب"
        )
    # Validate before any escalation side effect.
    preferred_visit_at = validate_preferred_visit_at(
        getattr(data, "preferred_visit_at", None)
    )
    preferred_visit_note = (
        (getattr(data, "preferred_visit_note", None) or "").strip() or None
    )
    analysis = analyze_description(data.description)
    # Escalate before creating anything, even on the confirm path.
    customer = _require_customer(db, customer_id)
    emergency_service.escalate_if_critical(db, customer, analysis)

    with write_transaction(db):
        customer = db.get(User, customer_id)
        if customer is None or customer.role != UserRole.CUSTOMER:
            raise ServiceError(403, "إنشاء البلاغات متاح للعملاء فقط")

        ticket = Ticket(
            title=_auto_title(analysis),
            description=analysis.description,
            maintenance_type=analysis.maintenance_type,
            building_number=customer.building_number or "",
            apartment_number=customer.apartment_number or "",
            severity=analysis.severity,
            priority=analysis.priority,
            severity_floor=analysis.severity,
            classification_source="system_rules",
            fault_location=analysis.fault_location,
            started_since=analysis.started_since,
            status=TicketStatus.NEW,
            customer_id=customer_id,
            preferred_visit_at=preferred_visit_at,
            preferred_visit_note=preferred_visit_note,
        )
        created_base = _now()
        ticket.created_at = created_base
        sla_service.apply_sla_deadlines(ticket, created_base)
        # Persist the experimental ML suggestion for admin review /
        # real training data. Suggestion only: rules above already
        # decided type/severity/priority/safety; classify() returns
        # None on any failure and never blocks creation.
        ticket.rules_category = analysis.maintenance_type
        ml = ml_classify(analysis.description)
        if ml:
            ticket.ml_category = ml["category"]
            ticket.ml_category_ar = ml["category_ar"]
            ticket.ml_confidence = ml["confidence"]
            ticket.ml_low_confidence = ml["low_confidence"]
            ticket.ml_model_version = ml["model_version"]
        db.add(ticket)
        db.flush()

        record_history(
            db,
            ticket,
            TicketEventType.CREATED,
            actor_id=customer_id,
            from_status=None,
            to_status=TicketStatus.NEW,
            details="تم إنشاء البلاغ بعد مراجعة العميل وتأكيده",
        )

        if analysis.is_emergency:
            ticket.waiting_reason = (
                "حالة حرجة مصعّدة إلى الإدارة؛ بانتظار إسناد يدوي من المدير"
            )
            emergency_service.link_event_to_ticket(
                db, customer_id, analysis.description, ticket.id
            )
            record_history(
                db,
                ticket,
                TicketEventType.WAITING_ASSIGNMENT,
                actor_id=customer_id,
                from_status=TicketStatus.NEW,
                to_status=TicketStatus.NEW,
                details="حالة حرجة مصعّدة فورًا إلى الإدارة؛ "
                "تجاوزت مسار الإسناد العادي",
            )
            notification_service.notify(
                db,
                customer_id,
                NotificationType.EMERGENCY_ESCALATED,
                "تم تصعيد حالتك الطارئة فورًا",
                f"بلاغك رقم {ticket.id} حالة سلامة حرجة وصُعّد إلى "
                "الإدارة مباشرة دون انتظار الإسناد العادي. "
                "اتبع تعليمات السلامة المعروضة.",
                ticket_id=ticket.id,
            )
            notification_service.notify_admins(
                db,
                NotificationType.EMERGENCY_ESCALATED,
                "بلاغ حرج مصعّد فورًا",
                f"أكّد العميل {customer.full_name} البلاغ الحرج رقم "
                f"{ticket.id} «{ticket.title}» وهو بانتظار تدخل الإدارة "
                "المباشر، دون إسناد عادي.",
                ticket_id=ticket.id,
            )
            ticket_id = ticket.id
            return _get_ticket_or_404(db, ticket_id)

        assignment = assign_ticket_in_transaction(
            db, ticket, actor_id=customer_id, notify_customer=False
        )
        if assignment is not None:
            technician = db.get(User, assignment.technician_id)
            notification_service.notify(
                db,
                customer_id,
                NotificationType.TICKET_ASSIGNED,
                "تم استلام بلاغك وإسناده إلى فني",
                f"تم إنشاء بلاغك رقم {ticket.id} «{ticket.title}» وإسناده إلى "
                f"الفني {technician.full_name if technician else ''} "
                "وهو بانتظار قبوله.",
                ticket_id=ticket.id,
            )
            admin_message = (
                f"أنشأ العميل {customer.full_name} البلاغ رقم {ticket.id} "
                f"«{ticket.title}» وتم إسناده إلى الفني "
                f"{technician.full_name if technician else ''}."
            )
        else:
            record_history(
                db,
                ticket,
                TicketEventType.WAITING_ASSIGNMENT,
                actor_id=customer_id,
                from_status=TicketStatus.NEW,
                to_status=TicketStatus.NEW,
                details=ticket.waiting_reason or "لا يوجد فني مؤهل متاح حاليًا؛ البلاغ بانتظار الإسناد",
            )
            notification_service.notify(
                db,
                customer_id,
                NotificationType.TICKET_WAITING,
                "تم استلام بلاغك وهو بانتظار الإسناد",
                f"تم إنشاء بلاغك رقم {ticket.id} «{ticket.title}» وهو بانتظار "
                "الإسناد لعدم توفر فني مناسب حاليًا؛ سيُسند تلقائيًا عند توفره.",
                ticket_id=ticket.id,
            )
            admin_message = (
                f"أنشأ العميل {customer.full_name} البلاغ رقم {ticket.id} "
                f"«{ticket.title}» وهو بانتظار الإسناد لعدم توفر فني مؤهل."
            )

        notification_service.notify_admins(
            db,
            NotificationType.TICKET_CREATED,
            "بلاغ صيانة جديد",
            admin_message,
            ticket_id=ticket.id,
        )
        ticket_id = ticket.id

    return _get_ticket_or_404(db, ticket_id)



def accept_ticket(db: Session, ticket_id: int, technician_id: int) -> Ticket:
    with write_transaction(db):
        ticket = _get_ticket_or_404(db, ticket_id)
        _require_current_technician(ticket, technician_id)
        if ticket.status != TicketStatus.ASSIGNED:
            raise ServiceError(409, "لا يمكن قبول البلاغ في حالته الحالية")
        assignment = _active_assignment(db, ticket_id)
        if assignment is None or assignment.status != AssignmentStatus.PENDING:
            raise ServiceError(409, "لا يوجد إسناد بانتظار القبول لهذا البلاغ")

        assignment.status = AssignmentStatus.ACCEPTED
        assignment.responded_at = _now()
        if ticket.responded_at is None:
            ticket.responded_at = assignment.responded_at
        previous = ticket.status
        ticket.status = TicketStatus.ACCEPTED
        db.flush()

        technician = db.get(User, technician_id)
        record_history(
            db, ticket, TicketEventType.ACCEPTED, actor_id=technician_id,
            from_status=previous, to_status=TicketStatus.ACCEPTED,
            details=f"قبل الفني {technician.full_name if technician else ''} البلاغ",
        )
        notification_service.notify(
            db, ticket.customer_id, NotificationType.TICKET_ACCEPTED,
            "قبل الفني بلاغك",
            f"قبل الفني {technician.full_name if technician else ''} بلاغك "
            f"رقم {ticket.id} «{ticket.title}» وسيحدد موعد الوصول.",
            ticket_id=ticket.id,
        )
    return _get_ticket_or_404(db, ticket_id)


def reject_ticket(
    db: Session, ticket_id: int, technician_id: int, reason: str
) -> Ticket:
    """Reject before accepting; reassignment happens in the same transaction."""
    with write_transaction(db):
        ticket = _get_ticket_or_404(db, ticket_id)
        _require_current_technician(ticket, technician_id)
        if ticket.status != TicketStatus.ASSIGNED:
            raise ServiceError(
                409,
                "لا يمكن رفض البلاغ في حالته الحالية؛ "
                "بعد القبول استخدم الاعتذار عن البلاغ",
            )
        assignment = _active_assignment(db, ticket_id)
        if assignment is None or assignment.status != AssignmentStatus.PENDING:
            raise ServiceError(409, "لا يوجد إسناد بانتظار الرد لهذا البلاغ")

        technician = db.get(User, technician_id)
        _close_assignment(assignment, AssignmentStatus.REJECTED, reason)
        previous = ticket.status
        _detach_technician(ticket)
        db.flush()

        record_history(
            db, ticket, TicketEventType.REJECTED, actor_id=technician_id,
            from_status=previous, to_status=TicketStatus.NEW,
            details=(
                f"رفض الفني {technician.full_name if technician else ''} "
                f"البلاغ. السبب: {reason}"
            ),
        )
        notification_service.notify_admins(
            db, NotificationType.TICKET_REJECTED,
            "رفض فني بلاغًا",
            f"رفض الفني {technician.full_name if technician else ''} البلاغ "
            f"رقم {ticket.id} «{ticket.title}». السبب: {reason}",
            ticket_id=ticket.id,
        )
        _reassign_after_refusal(db, ticket, technician_id, "رفض الفني", reason)
    return _get_ticket_or_404(db, ticket_id)


def withdraw_ticket(
    db: Session, ticket_id: int, technician_id: int, reason: str
) -> Ticket:
    """Apologize/withdraw after accepting, including after work has started;
    reassignment happens in the same transaction."""
    with write_transaction(db):
        ticket = _get_ticket_or_404(db, ticket_id)
        _require_current_technician(ticket, technician_id)
        if ticket.status not in (TicketStatus.ACCEPTED, TicketStatus.IN_PROGRESS):
            raise ServiceError(
                409,
                "الاعتذار متاح بعد قبول البلاغ فقط؛ "
                "قبل القبول استخدم رفض البلاغ",
            )
        assignment = _active_assignment(db, ticket_id)
        if assignment is None or assignment.status != AssignmentStatus.ACCEPTED:
            raise ServiceError(409, "لا يوجد إسناد مقبول لهذا البلاغ")

        technician = db.get(User, technician_id)
        _close_assignment(assignment, AssignmentStatus.WITHDRAWN, reason)
        previous = ticket.status
        _detach_technician(ticket)
        db.flush()

        record_history(
            db, ticket, TicketEventType.WITHDRAWN, actor_id=technician_id,
            from_status=previous, to_status=TicketStatus.NEW,
            details=(
                f"اعتذر الفني {technician.full_name if technician else ''} "
                f"عن البلاغ. السبب: {reason}"
            ),
        )
        notification_service.notify_admins(
            db, NotificationType.TICKET_WITHDRAWN,
            "اعتذر فني عن بلاغ",
            f"اعتذر الفني {technician.full_name if technician else ''} عن البلاغ "
            f"رقم {ticket.id} «{ticket.title}». السبب: {reason}",
            ticket_id=ticket.id,
        )
        _reassign_after_refusal(db, ticket, technician_id, "اعتذر الفني عن", reason)
    return _get_ticket_or_404(db, ticket_id)


def set_arrival(
    db: Session, ticket_id: int, technician_id: int, arrival_at: datetime
) -> Ticket:
    if arrival_at.tzinfo is None:
        arrival_at = arrival_at.replace(tzinfo=timezone.utc)
    if arrival_at <= _now():
        raise ServiceError(400, "موعد الوصول يجب أن يكون في المستقبل")

    with write_transaction(db):
        ticket = _get_ticket_or_404(db, ticket_id)
        _require_current_technician(ticket, technician_id)
        if ticket.status not in (TicketStatus.ACCEPTED, TicketStatus.IN_PROGRESS):
            raise ServiceError(
                409, "تحديد موعد الوصول متاح بعد قبول البلاغ فقط"
            )
        ticket.arrival_at = arrival_at
        db.flush()

        technician = db.get(User, technician_id)
        record_history(
            db, ticket, TicketEventType.ARRIVAL_SCHEDULED,
            actor_id=technician_id,
            from_status=ticket.status, to_status=ticket.status,
            details=f"حدد الفني موعد الوصول: {arrival_at.isoformat()}",
        )
        notification_service.notify(
            db, ticket.customer_id, NotificationType.ARRIVAL_SCHEDULED,
            "تم تحديد موعد وصول الفني",
            f"حدد الفني {technician.full_name if technician else ''} موعد "
            f"وصوله لبلاغك رقم {ticket.id} «{ticket.title}» في "
            f"{arrival_at.strftime('%Y-%m-%d %H:%M')} UTC.",
            ticket_id=ticket.id,
        )
    return _get_ticket_or_404(db, ticket_id)


def start_ticket(db: Session, ticket_id: int, technician_id: int) -> Ticket:
    with write_transaction(db):
        ticket = _get_ticket_or_404(db, ticket_id)
        _require_current_technician(ticket, technician_id)
        if ticket.status != TicketStatus.ACCEPTED:
            raise ServiceError(409, "لا يمكن بدء العمل على البلاغ في حالته الحالية")
        previous = ticket.status
        ticket.status = TicketStatus.IN_PROGRESS
        ticket.started_at = _now()
        db.flush()

        record_history(
            db, ticket, TicketEventType.STARTED, actor_id=technician_id,
            from_status=previous, to_status=TicketStatus.IN_PROGRESS,
            details="بدأ الفني العمل على البلاغ",
        )
        notification_service.notify(
            db, ticket.customer_id, NotificationType.TICKET_STARTED,
            "بدأ العمل على بلاغك",
            f"بدأ الفني العمل على بلاغك رقم {ticket.id} «{ticket.title}».",
            ticket_id=ticket.id,
        )
    return _get_ticket_or_404(db, ticket_id)


def complete_ticket(db: Session, ticket_id: int, technician_id: int) -> Ticket:
    with write_transaction(db):
        ticket = _get_ticket_or_404(db, ticket_id)
        _require_current_technician(ticket, technician_id)
        if ticket.status != TicketStatus.IN_PROGRESS:
            raise ServiceError(
                409, "إنهاء البلاغ متاح بعد بدء العمل عليه فقط"
            )
        assignment = _active_assignment(db, ticket_id)
        if assignment is not None:
            _close_assignment(assignment, AssignmentStatus.COMPLETED, None)
        previous = ticket.status
        ticket.status = TicketStatus.COMPLETED
        ticket.completed_at = _now()
        ticket.completion_count = (ticket.completion_count or 0) + 1
        db.flush()
        if ticket.preventive_occurrence_id:
            # Completing a preventive ticket advances its plan.
            from app.services import preventive_service

            preventive_service.on_ticket_completed(db, ticket)

        technician = db.get(User, technician_id)
        record_history(
            db, ticket, TicketEventType.COMPLETED, actor_id=technician_id,
            from_status=previous, to_status=TicketStatus.COMPLETED,
            details=f"أنهى الفني {technician.full_name if technician else ''} البلاغ",
        )
        notification_service.notify(
            db, ticket.customer_id, NotificationType.TICKET_COMPLETED,
            "اكتمل بلاغك",
            f"اكتمل العمل على بلاغك رقم {ticket.id} «{ticket.title}». "
            "يمكنك تقييم الخدمة أو إعادة فتح البلاغ من صفحته إن "
            "استمرت المشكلة.",
            ticket_id=ticket.id,
        )
        notification_service.notify_admins(
            db, NotificationType.TICKET_COMPLETED,
            "اكتمل بلاغ",
            f"أنهى الفني {technician.full_name if technician else ''} البلاغ "
            f"رقم {ticket.id} «{ticket.title}».",
            ticket_id=ticket.id,
        )
    return _get_ticket_or_404(db, ticket_id)


def cancel_ticket(
    db: Session, ticket_id: int, actor_id: int, reason: str
) -> Ticket:
    """Customer (owner) or admin cancels with a reason, at any stage except
    completed/already-cancelled — including after assignment or work start."""
    with write_transaction(db):
        ticket = _get_ticket_or_404(db, ticket_id)
        actor = db.get(User, actor_id)
        if actor is None:
            raise ServiceError(401, "يلزم تسجيل الدخول")
        if actor.role == UserRole.CUSTOMER and ticket.customer_id != actor_id:
            raise ServiceError(404, NOT_FOUND)
        if actor.role == UserRole.TECHNICIAN:
            raise ServiceError(403, "إلغاء البلاغ متاح للعميل صاحب البلاغ أو الإدارة")
        if ticket.status == TicketStatus.COMPLETED:
            raise ServiceError(409, "لا يمكن إلغاء بلاغ مكتمل")
        if ticket.status == TicketStatus.CANCELLED:
            raise ServiceError(409, "البلاغ ملغى بالفعل")

        technician_id = ticket.technician_id
        assignment = _active_assignment(db, ticket_id)
        if assignment is not None:
            _close_assignment(assignment, AssignmentStatus.CANCELLED, reason)
        previous = ticket.status
        ticket.status = TicketStatus.CANCELLED
        ticket.cancellation_reason = reason
        ticket.cancelled_at = _now()
        db.flush()
        record_audit(
            db, actor_id=actor_id, action="ticket.cancelled",
            entity_type="ticket", entity_id=ticket.id,
            before={"status": previous.value},
            after={"status": TicketStatus.CANCELLED.value},
            reason=reason,
        )

        record_history(
            db, ticket, TicketEventType.CANCELLED, actor_id=actor_id,
            from_status=previous, to_status=TicketStatus.CANCELLED,
            details=f"أُلغي البلاغ. السبب: {reason}",
        )
        if technician_id is not None:
            notification_service.notify(
                db, technician_id, NotificationType.TICKET_CANCELLED,
                "أُلغي بلاغ مسند إليك",
                f"أُلغي البلاغ رقم {ticket.id} «{ticket.title}» المسند إليك. "
                f"سبب الإلغاء: {reason}",
                ticket_id=ticket.id,
            )
        notification_service.notify(
            db, ticket.customer_id, NotificationType.TICKET_CANCELLED,
            "أُلغي بلاغك",
            f"أُلغي بلاغك رقم {ticket.id} «{ticket.title}». السبب: {reason}",
            ticket_id=ticket.id,
        )
        notification_service.notify_admins(
            db, NotificationType.TICKET_CANCELLED,
            "أُلغي بلاغ",
            f"أُلغي البلاغ رقم {ticket.id} «{ticket.title}». السبب: {reason}",
            ticket_id=ticket.id,
            exclude_user_id=actor_id if actor.role == UserRole.ADMIN else None,
        )
    return _get_ticket_or_404(db, ticket_id)


def admin_assign_ticket(db: Session, ticket_id: int, admin_id: int) -> Ticket:
    """Admin manually triggers automatic assignment for a waiting ticket."""
    with write_transaction(db):
        ticket = _get_ticket_or_404(db, ticket_id)
        if ticket.status != TicketStatus.NEW or ticket.technician_id is not None:
            raise ServiceError(409, "البلاغ ليس بانتظار الإسناد")
        assignment = assign_ticket_in_transaction(db, ticket, actor_id=admin_id)
        if assignment is None:
            raise ServiceError(
                409,
                ticket.waiting_reason
                or "لا يوجد فني مؤهل متاح حاليًا لإسناد هذا البلاغ",
            )
        if ticket.responded_at is None:
            ticket.responded_at = _now()
        record_audit(
            db, actor_id=admin_id, action="ticket.assigned",
            entity_type="ticket", entity_id=ticket.id,
            before={"technician_id": None, "status": TicketStatus.NEW.value},
            after={
                "technician_id": assignment.technician_id,
                "status": TicketStatus.ASSIGNED.value,
            },
        )
        db.flush()
    return _get_ticket_or_404(db, ticket_id)


def admin_assign_specific_ticket(
    db: Session,
    ticket_id: int,
    admin_id: int,
    technician_id: int,
    reason: str,
    confirm_mismatch: bool = False,
) -> Ticket:
    """Admin override: assign a named technician to a waiting ticket
    (including critical tickets waiting on the admin). Mismatches
    (specialty/zone/schedule/leave/cap/inactive/refused-before) are
    warnings: without ``confirm_mismatch`` the call fails 409 listing
    them; with it, the override proceeds and is audited with the
    warnings recorded."""
    reason = (reason or "").strip()
    if len(reason) < 3:
        raise ServiceError(422, "سبب الإسناد اليدوي إلزامي")
    with write_transaction(db):
        ticket = _get_ticket_or_404(db, ticket_id)
        if ticket.status != TicketStatus.NEW or ticket.technician_id is not None:
            raise ServiceError(409, "البلاغ ليس بانتظار الإسناد")
        technician = db.get(User, technician_id)
        if technician is None or technician.role != UserRole.TECHNICIAN:
            raise ServiceError(404, "الفني غير موجود")
        open_count = (
            db.query(Ticket)
            .filter(
                Ticket.technician_id == technician.id,
                Ticket.status.in_(OPEN_TICKET_STATUSES),
            )
            .count()
        )
        warnings = match_blockers(
            technician, ticket, open_count=open_count
        )
        if technician.id in refused_technician_ids(db, ticket.id):
            warnings.append("سبق أن رفض هذا البلاغ أو اعتذر عنه")
        if warnings and not confirm_mismatch:
            raise ServiceError(
                409,
                "تنبيه عدم تطابق: " + "؛ ".join(warnings)
                + ". أكّد التجاوز للإسناد رغم ذلك.",
            )
        assignment = assign_specific_technician_in_transaction(
            db, ticket, technician, admin_id, reason
        )
        if ticket.responded_at is None:
            ticket.responded_at = _now()
        record_audit(
            db, actor_id=admin_id, action="ticket.assigned_manual",
            entity_type="ticket", entity_id=ticket.id,
            before={"technician_id": None, "status": TicketStatus.NEW.value},
            after={
                "technician_id": assignment.technician_id,
                "status": TicketStatus.ASSIGNED.value,
                "mismatch_warnings": warnings,
                "override_confirmed": bool(warnings and confirm_mismatch),
            },
            reason=reason,
        )
        db.flush()
    return _get_ticket_or_404(db, ticket_id)


def admin_reassign_ticket(
    db: Session, ticket_id: int, admin_id: int, reason: str
) -> Ticket:
    """Admin forces reassignment away from the current technician."""
    with write_transaction(db):
        ticket = _get_ticket_or_404(db, ticket_id)
        if ticket.status not in OPEN_TICKET_STATUSES or ticket.technician_id is None:
            raise ServiceError(409, "لا يوجد فني حالي لإعادة إسناد البلاغ منه")
        assignment = _active_assignment(db, ticket_id)
        previous_technician_id = ticket.technician_id
        if assignment is not None:
            _close_assignment(assignment, AssignmentStatus.WITHDRAWN, reason)
        previous = ticket.status
        _detach_technician(ticket)
        db.flush()

        record_history(
            db, ticket, TicketEventType.REASSIGNED, actor_id=admin_id,
            from_status=previous, to_status=TicketStatus.NEW,
            details=f"أعادت الإدارة إسناد البلاغ. السبب: {reason}",
        )
        notification_service.notify(
            db, previous_technician_id, NotificationType.TICKET_REASSIGNED,
            "أعيد إسناد بلاغ كان لديك",
            f"أعادت الإدارة إسناد البلاغ رقم {ticket.id} «{ticket.title}» "
            f"إلى فني آخر. السبب: {reason}",
            ticket_id=ticket.id,
        )
        _reassign_after_refusal(
            db, ticket, admin_id, "أعادت الإدارة إسناد", reason
        )
        record_audit(
            db, actor_id=admin_id, action="ticket.reassigned",
            entity_type="ticket", entity_id=ticket.id,
            before={"technician_id": previous_technician_id},
            after={"technician_id": ticket.technician_id},
            reason=reason,
        )
        db.flush()
    return _get_ticket_or_404(db, ticket_id)


def assign_waiting_tickets(db: Session, actor_id: int | None = None) -> int:
    """Try to assign every waiting ticket, oldest first.

    Called when a technician is created or re-activated so waiting tickets
    do not stay stuck. Each ticket is handled in its own transaction.
    Returns how many tickets were assigned.
    """
    waiting_ids = [
        ticket_id
        for (ticket_id,) in db.query(Ticket.id)
        .filter(
            Ticket.status == TicketStatus.NEW,
            Ticket.technician_id.is_(None),
        )
        .order_by(Ticket.id.asc())
        .all()
    ]
    db.rollback()  # end the read transaction before taking write locks

    assigned = 0
    for ticket_id in waiting_ids:
        with write_transaction(db):
            ticket = db.get(Ticket, ticket_id)
            if (
                ticket is None
                or ticket.status != TicketStatus.NEW
                or ticket.technician_id is not None
            ):
                continue
            if assign_ticket_in_transaction(db, ticket, actor_id=actor_id):
                assigned += 1
    return assigned


def reassign_open_tickets_of_technician(
    db: Session, technician_id: int, reason: str
) -> int:
    """Move a (deactivated) technician's open tickets to other technicians."""
    ticket_ids = [
        ticket_id
        for (ticket_id,) in db.query(Ticket.id)
        .filter(
            Ticket.technician_id == technician_id,
            Ticket.status.in_(OPEN_TICKET_STATUSES),
        )
        .order_by(Ticket.id.asc())
        .all()
    ]
    db.rollback()

    moved = 0
    for ticket_id in ticket_ids:
        with write_transaction(db):
            ticket = db.get(Ticket, ticket_id)
            if (
                ticket is None
                or ticket.technician_id != technician_id
                or ticket.status not in OPEN_TICKET_STATUSES
            ):
                continue
            assignment = _active_assignment(db, ticket_id)
            if assignment is not None:
                _close_assignment(assignment, AssignmentStatus.WITHDRAWN, reason)
            previous = ticket.status
            _detach_technician(ticket)
            db.flush()
            record_history(
                db, ticket, TicketEventType.REASSIGNED,
                actor_id=None,
                from_status=previous, to_status=TicketStatus.NEW,
                details=f"أعيد إسناد البلاغ تلقائيًا. السبب: {reason}",
            )
            _reassign_after_refusal(db, ticket, technician_id, "تعذّر استمرار الفني في", reason)
            moved += 1
    return moved


def reopen_ticket(
    db: Session, ticket_id: int, actor_id: int, reason: str
) -> Ticket:
    """Reopen a completed ticket (customer owner within the window,
    or an admin anytime) with a mandatory reason.

    The ticket re-enters the normal lifecycle: status NEW, previous
    technician detached, SLA deadlines recomputed from the reopen
    moment (fresh response/resolution windows, escalation reset),
    and automatic assignment reuses the existing machinery. The
    previous technician is *eligible* again under the normal rules
    (only technicians who rejected/withdrew are excluded) and, if
    chosen, receives a brand-new assignment to accept; until then
    they have no access to the ticket, exactly like any former
    technician. Critical tickets keep the safety bypass: they are
    never auto-assigned on reopen and wait for the admin.

    Existing ratings are preserved and marked pre-reopen; the next
    completion can be rated again. Cancelled tickets cannot reopen.
    """
    reason = (reason or "").strip()
    if len(reason) < 3:
        raise ServiceError(422, "سبب إعادة الفتح إلزامي")
    with write_transaction(db):
        ticket = _get_ticket_or_404(db, ticket_id)
        actor = db.get(User, actor_id)
        if actor is None:
            raise ServiceError(401, "يلزم تسجيل الدخول")
        if actor.role == UserRole.CUSTOMER and ticket.customer_id != actor_id:
            raise ServiceError(404, NOT_FOUND)
        if actor.role == UserRole.TECHNICIAN:
            raise ServiceError(
                403, "إعادة فتح البلاغ متاحة للعميل صاحب البلاغ أو الإدارة"
            )
        if ticket.status == TicketStatus.CANCELLED:
            raise ServiceError(409, "لا يمكن إعادة فتح بلاغ ملغى")
        if ticket.status != TicketStatus.COMPLETED:
            raise ServiceError(
                409, "إعادة الفتح متاحة للبلاغات المكتملة فقط"
            )
        now = _now()
        if actor.role == UserRole.CUSTOMER:
            completed_at = ticket.completed_at
            if completed_at is not None and completed_at.tzinfo is None:
                completed_at = completed_at.replace(tzinfo=timezone.utc)
            if completed_at is None or now > completed_at + timedelta(
                days=settings.REOPEN_WINDOW_DAYS
            ):
                raise ServiceError(
                    409,
                    "انتهت مهلة إعادة الفتح "
                    f"({settings.REOPEN_WINDOW_DAYS} يومًا من الإنهاء)؛ "
                    "تواصل مع الإدارة أو أنشئ بلاغًا جديدًا",
                )

        previous_technician_id = ticket.technician_id
        previous_completed_at = ticket.completed_at
        # Preserve prior ratings, clearly marked as pre-reopen.
        db.query(TicketRating).filter(
            TicketRating.ticket_id == ticket.id
        ).update(
            {TicketRating.is_pre_reopen: True},
            synchronize_session=False,
        )
        ticket.reopen_count = (ticket.reopen_count or 0) + 1
        ticket.reopened_at = now
        ticket.last_reopen_reason = reason
        ticket.status = TicketStatus.NEW
        ticket.technician_id = None
        ticket.arrival_at = None
        ticket.started_at = None
        ticket.completed_at = None
        ticket.responded_at = None
        ticket.sla_escalation_level = 0
        ticket.sla_escalated_at = None
        # Fresh SLA windows counted from the reopen moment.
        sla_service.apply_sla_deadlines(ticket, now)
        db.flush()

        record_history(
            db, ticket, TicketEventType.REOPENED, actor_id=actor_id,
            from_status=TicketStatus.COMPLETED,
            to_status=TicketStatus.NEW,
            details=(
                f"أُعيد فتح البلاغ (المرة {ticket.reopen_count}). "
                f"السبب: {reason}"
            ),
        )
        record_audit(
            db, actor_id=actor_id, action="ticket.reopened",
            entity_type="ticket", entity_id=ticket.id,
            before={
                "status": TicketStatus.COMPLETED.value,
                "technician_id": previous_technician_id,
                "completed_at": (
                    previous_completed_at.isoformat()
                    if previous_completed_at else None
                ),
            },
            after={
                "status": TicketStatus.NEW.value,
                "reopen_count": ticket.reopen_count,
            },
            reason=reason,
        )
        if actor.role == UserRole.ADMIN:
            notification_service.notify(
                db, ticket.customer_id,
                NotificationType.TICKET_REOPENED,
                "أُعيد فتح بلاغك",
                f"أعادت الإدارة فتح بلاغك رقم {ticket.id} "
                f"«{ticket.title}». السبب: {reason}",
                ticket_id=ticket.id,
            )
        notification_service.notify_admins(
            db, NotificationType.TICKET_REOPENED,
            "أُعيد فتح بلاغ مكتمل",
            f"أُعيد فتح البلاغ رقم {ticket.id} «{ticket.title}» "
            f"(المرة {ticket.reopen_count}). السبب: {reason}",
            ticket_id=ticket.id,
            exclude_user_id=actor_id if actor.role == UserRole.ADMIN else None,
        )
        if previous_technician_id is not None:
            notification_service.notify(
                db, previous_technician_id,
                NotificationType.TICKET_REOPENED,
                "أُعيد فتح بلاغ أنهيته",
                f"أُعيد فتح البلاغ رقم {ticket.id} «{ticket.title}» "
                "الذي أنهيته سابقًا، وسيُعاد إسناده وفق قواعد "
                f"الإسناد المعتادة. السبب: {reason}",
                ticket_id=ticket.id,
            )

        if ticket.severity == TicketSeverity.CRITICAL:
            ticket.waiting_reason = (
                "بلاغ حرج مصعّد إلى الإدارة؛ بانتظار إسناد يدوي من المدير"
            )
            # Safety bypass preserved: critical tickets are never
            # auto-assigned, including on reopen.
            record_history(
                db, ticket, TicketEventType.WAITING_ASSIGNMENT,
                actor_id=actor_id,
                from_status=TicketStatus.NEW,
                to_status=TicketStatus.NEW,
                details="بلاغ حرج مصعّد إلى الإدارة؛ تجاوز مسار "
                "الإسناد العادي عند إعادة الفتح",
            )
            notification_service.notify_admins(
                db, NotificationType.EMERGENCY_ESCALATED,
                "بلاغ حرج أُعيد فتحه ويحتاج تدخل الإدارة",
                f"البلاغ الحرج رقم {ticket.id} «{ticket.title}» "
                "أُعيد فتحه وهو بانتظار تدخل الإدارة المباشر، "
                "دون إسناد عادي.",
                ticket_id=ticket.id,
            )
        else:
            assignment = assign_ticket_in_transaction(
                db, ticket, actor_id=actor_id, notify_customer=False
            )
            if assignment is not None:
                technician = db.get(User, assignment.technician_id)
                notification_service.notify(
                    db, ticket.customer_id,
                    NotificationType.TICKET_REOPENED
                    if actor.role == UserRole.CUSTOMER
                    else NotificationType.TICKET_ASSIGNED,
                    "أُعيد فتح بلاغك وأُسند إلى فني"
                    if actor.role == UserRole.CUSTOMER
                    else "أُسند بلاغك المعاد فتحه إلى فني",
                    f"البلاغ رقم {ticket.id} «{ticket.title}» أُسند "
                    f"إلى الفني {technician.full_name if technician else ''} "
                    "وهو بانتظار قبوله.",
                    ticket_id=ticket.id,
                )
            else:
                record_history(
                    db, ticket, TicketEventType.WAITING_ASSIGNMENT,
                    actor_id=actor_id,
                    from_status=TicketStatus.NEW,
                    to_status=TicketStatus.NEW,
                    details=ticket.waiting_reason or (
                    "لا يوجد فني مؤهل متاح حاليًا؛ البلاغ "
                    "المعاد فتحه بانتظار الإسناد"
                ),
                )
                if actor.role == UserRole.CUSTOMER:
                    notification_service.notify(
                        db, ticket.customer_id,
                        NotificationType.TICKET_REOPENED,
                        "أُعيد فتح بلاغك وهو بانتظار الإسناد",
                        f"أُعيد فتح بلاغك رقم {ticket.id} "
                        f"«{ticket.title}» وهو بانتظار إسناد فني "
                        "متاح؛ سيُسند تلقائيًا عند توفره.",
                        ticket_id=ticket.id,
                    )
                notification_service.notify_admins(
                    db, NotificationType.TICKET_WAITING,
                    "بلاغ معاد فتحه بانتظار الإسناد",
                    f"البلاغ رقم {ticket.id} «{ticket.title}» أُعيد "
                    "فتحه وبانتظار الإسناد؛ لا يوجد فني مؤهل متاح "
                    "حاليًا.",
                    ticket_id=ticket.id,
                )
    return _get_ticket_or_404(db, ticket_id)


# ---------------------------------------------------------------------------
# Customer smoothness: duplicate check + reschedule request
# ---------------------------------------------------------------------------

# Normalized-Arabic token overlap (Jaccard) against the customer's own
# open tickets. Thresholds: similarity >= 0.35 always flags; >= 0.25
# flags when the maintenance type also matches (the type sent by the
# client, or the rules-inferred type when none is sent). Advisory
# only: it never blocks creation and has no side effects.
DUPLICATE_SIMILARITY_THRESHOLD = 0.35
DUPLICATE_SAME_TYPE_THRESHOLD = 0.25

_ARABIC_STOPWORDS = {
    "في", "من", "الي", "علي", "عند", "يوجد", "هناك", "هذا", "هذه",
    "مع", "ما", "لا", "لم", "لن", "منذ", "جدا", "ارجو", "يرجي",
    "بعد", "قبل", "بين", "كل", "اي", "هو", "هي", "ان", "كان",
    "لدي", "لدينا", "عندي", "تم", "يتم", "غير", "ذو", "ذات",
}


def _duplicate_tokens(text: str) -> set[str]:
    import re

    from app.services.analysis_service import _normalize

    tokens = set()
    for token in re.findall(r"[0-9a-z\u0600-\u06ff]+", _normalize(text)):
        if len(token) < 2 or token in _ARABIC_STOPWORDS:
            continue
        # Fold the definite article so «المغسلة» ~ «مغسلة».
        if token.startswith("ال") and len(token) > 4:
            token = token[2:]
        tokens.add(token)
    return tokens


def check_duplicates(
    db: Session, customer_id: int, description: str,
    maintenance_type: str | None = None,
) -> list[dict]:
    """Possible duplicates among the customer's own open tickets."""
    tokens = _duplicate_tokens(description)
    if not tokens:
        return []
    wanted_type = (maintenance_type or "").strip() or analyze_description(
        description
    ).maintenance_type
    open_statuses = [
        TicketStatus.NEW, TicketStatus.ASSIGNED,
        TicketStatus.ACCEPTED, TicketStatus.IN_PROGRESS,
    ]
    tickets = (
        db.query(Ticket)
        .filter(
            Ticket.customer_id == customer_id,
            Ticket.status.in_(open_statuses),
        )
        .order_by(Ticket.id.desc())
        .limit(100)
        .all()
    )
    results = []
    for ticket in tickets:
        other = _duplicate_tokens(ticket.description)
        if not other:
            continue
        similarity = len(tokens & other) / len(tokens | other)
        same_type = ticket.maintenance_type == wanted_type
        if similarity >= DUPLICATE_SIMILARITY_THRESHOLD or (
            same_type and similarity >= DUPLICATE_SAME_TYPE_THRESHOLD
        ):
            results.append({
                "id": ticket.id,
                "title": ticket.title,
                "status": ticket.status,
                "maintenance_type": ticket.maintenance_type,
                "created_at": ticket.created_at,
                "similarity": round(similarity, 3),
            })
    results.sort(key=lambda item: (-item["similarity"], -item["id"]))
    return results[:3]


def request_reschedule(
    db: Session, customer_id: int, ticket_id: int, data
) -> Ticket:
    """Customer owner asks for a different visit time on an open ticket.

    Updates the preferred-visit fields, posts a shared comment (so the
    request is visible in the thread), records history + audit, and
    notifies admins and the assigned technician. It does not change
    SLA, assignment, severity or status.
    """
    from app.models.ticket_comment import CommentVisibility, TicketComment

    preferred_at = validate_preferred_visit_at(data.preferred_visit_at)
    note = ((data.note or data.preferred_visit_note) or "").strip() or None
    with write_transaction(db):
        ticket = db.get(Ticket, ticket_id)
        if ticket is None or ticket.customer_id != customer_id:
            raise ServiceError(404, NOT_FOUND)
        if ticket.status in (TicketStatus.COMPLETED, TicketStatus.CANCELLED):
            raise ServiceError(
                409, "البلاغ مغلق؛ لا يمكن طلب إعادة جدولة الزيارة"
            )
        customer = db.get(User, customer_id)
        before = {
            "preferred_visit_at": str(ticket.preferred_visit_at),
            "preferred_visit_note": ticket.preferred_visit_note,
        }
        ticket.preferred_visit_at = preferred_at
        ticket.preferred_visit_note = note
        db.flush()
        when_text = preferred_at.strftime("%Y-%m-%d %H:%M UTC")
        body = (
            f"طلب إعادة جدولة الزيارة: أفضّل أن تكون الزيارة في "
            f"{when_text}."
        )
        if note:
            body += f" ملاحظة: {note}"
        comment = TicketComment(
            ticket_id=ticket.id,
            author_id=customer_id,
            visibility=CommentVisibility.SHARED,
            body=body,
        )
        db.add(comment)
        db.flush()
        record_history(
            db, ticket, TicketEventType.RESCHEDULE_REQUESTED,
            actor_id=customer_id,
            details=f"طلب العميل إعادة جدولة الزيارة إلى {when_text}",
        )
        record_audit(
            db, actor_id=customer_id,
            action="ticket.reschedule_requested",
            entity_type="ticket", entity_id=ticket.id,
            before=before,
            after={
                "preferred_visit_at": str(preferred_at),
                "preferred_visit_note": note,
                "comment_id": comment.id,
            },
        )
        message = (
            f"طلب العميل {customer.full_name if customer else ''} "
            f"إعادة جدولة زيارة البلاغ رقم {ticket.id} "
            f"«{ticket.title}» إلى {when_text}."
            + (f" ملاحظة: {note}" if note else "")
        )
        notification_service.notify_admins(
            db, NotificationType.RESCHEDULE_REQUEST,
            "طلب إعادة جدولة زيارة", message, ticket_id=ticket.id,
        )
        if ticket.technician_id is not None:
            notification_service.notify(
                db, ticket.technician_id,
                NotificationType.RESCHEDULE_REQUEST,
                "طلب إعادة جدولة زيارة", message, ticket_id=ticket.id,
            )
        result_id = ticket.id
    return _get_ticket_or_404(db, result_id)
