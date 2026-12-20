
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.user import User, UserRole
from app.models.ticket import Ticket, TicketStatus
from app.models.ticket_assignment import (
    TicketAssignment,
    AssignmentStatus,
)


OPEN_TICKET_STATUSES = [
    TicketStatus.ASSIGNED,
    TicketStatus.ACCEPTED,
    TicketStatus.IN_PROGRESS,
]


def assign_ticket(
    db: Session,
    ticket: Ticket,
) -> TicketAssignment | None:
    """
    Assign a new ticket to the eligible technician
    with the lowest open workload.

    When workloads are equal, prefer the technician
    who has gone longest without receiving an assignment.

    SQLite concurrency is handled using BEGIN IMMEDIATE.
    """

    # Finish the previous transaction before acquiring the SQLite write lock.
    if db.in_transaction():
        db.commit()

    try:
        # Acquire SQLite write lock before reading assignment data.
        db.connection().exec_driver_sql("BEGIN IMMEDIATE")
        db.expire_all()

        # Reload the ticket inside the protected transaction.
        current_ticket = db.get(Ticket, ticket.id)

        if (
            current_ticket is None
            or current_ticket.status != TicketStatus.NEW
            or current_ticket.technician_id is not None
        ):
            db.rollback()
            return None

        # Get all active technicians.
        technicians = (
            db.query(User)
            .filter(
                User.role == UserRole.TECHNICIAN,
                User.is_active.is_(True),
            )
            .all()
        )

        if not technicians:
            db.rollback()
            return None

        # Calculate each technician's open workload.
        workload_rows = (
            db.query(
                Ticket.technician_id,
                func.count(Ticket.id),
            )
            .filter(
                Ticket.technician_id.isnot(None),
                Ticket.status.in_(OPEN_TICKET_STATUSES),
            )
            .group_by(Ticket.technician_id)
            .all()
        )

        workloads = {
            technician_id: count
            for technician_id, count in workload_rows
        }

        # Get each technician's most recent assignment.
        last_assignment_rows = (
            db.query(
                TicketAssignment.technician_id,
                func.max(TicketAssignment.assigned_at),
            )
            .group_by(TicketAssignment.technician_id)
            .all()
        )

        last_assignments = {
            technician_id: assigned_at
            for technician_id, assigned_at in last_assignment_rows
        }

        # Select the technician with the lowest workload.
        # Break ties using the oldest assignment history.
        selected_technician = min(
            technicians,
            key=lambda technician: (
                workloads.get(technician.id, 0),
                last_assignments.get(technician.id) is not None,
                (
                    last_assignments.get(technician.id).timestamp()
                    if last_assignments.get(technician.id) is not None
                    else 0
                ),
                technician.id,
            ),
        )

        # Create a new assignment history record.
        assignment = TicketAssignment(
            ticket_id=current_ticket.id,
            technician_id=selected_technician.id,
            status=AssignmentStatus.PENDING,
        )

        current_ticket.technician_id = selected_technician.id
        current_ticket.status = TicketStatus.ASSIGNED

        db.add(assignment)

        # Commit ticket update and assignment together.
        db.commit()
        db.refresh(assignment)

        return assignment

    except Exception:
        db.rollback()
        raise
