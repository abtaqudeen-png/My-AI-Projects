"""Automatic ticket assignment.

Selection rules:
- only active technicians are eligible;
- technicians who already rejected or withdrew from this ticket are excluded
  (plus any extra exclusions the caller passes, e.g. the current technician
  during an admin-forced reassignment);
- the eligible technician with the fewest open tickets wins;
- ties are broken by rotation: whoever has gone longest without an
  assignment (never-assigned first), then by lowest id for determinism.

Every attempt creates a new ``TicketAssignment`` row; previous rows are
closed, never deleted or overwritten. A partial unique index additionally
guarantees at most one active assignment per ticket.

``assign_ticket_in_transaction`` assumes the caller already holds the write
lock (see ``app.services.transactions.write_transaction``) so workload reads
and the assignment write are atomic. ``assign_ticket`` is the standalone
wrapper that takes the lock itself.
"""

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.notification import NotificationType
from app.models.ticket import Ticket, TicketStatus
from app.models.ticket_assignment import AssignmentStatus, TicketAssignment
from app.models.ticket_history import TicketEventType
from app.models.user import User, UserRole
from app.services import notification_service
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

# Technicians who refused this ticket must not be offered it again.
REFUSED_ASSIGNMENT_STATUSES = [
    AssignmentStatus.REJECTED,
    AssignmentStatus.WITHDRAWN,
]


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


def choose_technician(
    db: Session,
    excluded_ids: set[int] | None = None,
) -> User | None:
    excluded_ids = excluded_ids or set()

    technicians = (
        db.query(User)
        .filter(
            User.role == UserRole.TECHNICIAN,
            User.is_active.is_(True),
        )
        .all()
    )
    technicians = [t for t in technicians if t.id not in excluded_ids]
    if not technicians:
        return None

    workload_rows = (
        db.query(Ticket.technician_id, func.count(Ticket.id))
        .filter(
            Ticket.technician_id.isnot(None),
            Ticket.status.in_(OPEN_TICKET_STATUSES),
        )
        .group_by(Ticket.technician_id)
        .all()
    )
    workloads = {technician_id: count for technician_id, count in workload_rows}

    # Most recent assignment per technician, for rotation tie-breaking.
    # ``max(id)`` breaks same-second timestamp ties in true creation order.
    last_rows = (
        db.query(
            TicketAssignment.technician_id,
            func.max(TicketAssignment.assigned_at),
            func.max(TicketAssignment.id),
        )
        .group_by(TicketAssignment.technician_id)
        .all()
    )
    last_assignments = {
        technician_id: (assigned_at, assignment_id)
        for technician_id, assigned_at, assignment_id in last_rows
    }

    def sort_key(technician: User):
        last = last_assignments.get(technician.id)
        return (
            workloads.get(technician.id, 0),
            last is not None,
            last[0].timestamp() if last and last[0] is not None else 0,
            last[1] if last else 0,
            technician.id,
        )

    return min(technicians, key=sort_key)


def assign_ticket_in_transaction(
    db: Session,
    ticket: Ticket,
    actor_id: int | None = None,
    excluded_ids: set[int] | None = None,
    notify_customer: bool = True,
) -> TicketAssignment | None:
    """Assign ``ticket`` (status NEW, no technician) inside the caller's
    write transaction. Returns ``None`` when no eligible technician exists,
    leaving the ticket waiting (status NEW)."""
    if ticket.status != TicketStatus.NEW or ticket.technician_id is not None:
        return None

    excluded = refused_technician_ids(db, ticket.id)
    if excluded_ids:
        excluded |= excluded_ids

    technician = choose_technician(db, excluded)
    if technician is None:
        return None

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
    db.flush()

    record_history(
        db,
        ticket,
        TicketEventType.ASSIGNED,
        actor_id=actor_id,
        from_status=previous_status,
        to_status=TicketStatus.ASSIGNED,
        details=f"تم إسناد البلاغ إلى الفني {technician.full_name}",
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


def assign_ticket(db: Session, ticket: Ticket) -> TicketAssignment | None:
    """Standalone assignment: takes the write lock, then assigns atomically.

    Returns ``None`` if the ticket is not waiting for assignment or no
    eligible technician is available.
    """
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
