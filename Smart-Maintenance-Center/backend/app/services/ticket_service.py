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

from datetime import datetime, timezone

from sqlalchemy.orm import Session, joinedload

from app.models.notification import NotificationType
from app.models.ticket import Ticket, TicketStatus
from app.models.ticket_assignment import AssignmentStatus, TicketAssignment
from app.models.ticket_history import TicketEventType, TicketHistory
from app.models.user import User, UserRole
from app.schemas.ticket import TicketCreate
from app.services import notification_service
from app.services.assignment_service import (
    ACTIVE_ASSIGNMENT_STATUSES,
    OPEN_TICKET_STATUSES,
    assign_ticket_in_transaction,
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
) -> list[Ticket]:
    query = _visible_query(db, user)
    if status is not None:
        query = query.filter(Ticket.status == status)
    return query.order_by(Ticket.id.desc()).offset(offset).limit(limit).all()


def get_visible_ticket(db: Session, user: User, ticket_id: int) -> Ticket:
    ticket = _visible_query(db, user).filter(Ticket.id == ticket_id).first()
    if ticket is None:
        raise ServiceError(404, NOT_FOUND)
    return ticket


def get_ticket_history(db: Session, user: User, ticket_id: int) -> list[TicketHistory]:
    get_visible_ticket(db, user, ticket_id)
    return (
        db.query(TicketHistory)
        .options(joinedload(TicketHistory.actor))
        .filter(TicketHistory.ticket_id == ticket_id)
        .order_by(TicketHistory.id.asc())
        .all()
    )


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
            details="لا يوجد فني مؤهل متاح حاليًا؛ البلاغ بانتظار الإسناد",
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

def create_ticket(db: Session, customer_id: int, data: TicketCreate) -> Ticket:
    with write_transaction(db):
        customer = db.get(User, customer_id)
        if customer is None or customer.role != UserRole.CUSTOMER:
            raise ServiceError(403, "إنشاء البلاغات متاح للعملاء فقط")

        ticket = Ticket(
            title=data.title,
            description=data.description,
            maintenance_type=data.maintenance_type,
            building_number=data.building_number,
            apartment_number=data.apartment_number,
            severity=data.severity,
            priority=data.priority,
            status=TicketStatus.NEW,
            customer_id=customer_id,
        )
        db.add(ticket)
        db.flush()

        record_history(
            db,
            ticket,
            TicketEventType.CREATED,
            actor_id=customer_id,
            from_status=None,
            to_status=TicketStatus.NEW,
            details="تم إنشاء البلاغ",
        )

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
                details="لا يوجد فني مؤهل متاح حاليًا؛ البلاغ بانتظار الإسناد",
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
        db.flush()

        technician = db.get(User, technician_id)
        record_history(
            db, ticket, TicketEventType.COMPLETED, actor_id=technician_id,
            from_status=previous, to_status=TicketStatus.COMPLETED,
            details=f"أنهى الفني {technician.full_name if technician else ''} البلاغ",
        )
        notification_service.notify(
            db, ticket.customer_id, NotificationType.TICKET_COMPLETED,
            "اكتمل بلاغك",
            f"اكتمل العمل على بلاغك رقم {ticket.id} «{ticket.title}».",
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
                409, "لا يوجد فني مؤهل متاح حاليًا لإسناد هذا البلاغ"
            )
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
