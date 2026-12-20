"""Response serializers that add human-readable names to ORM rows."""

from app.models.ticket import Ticket
from app.models.ticket_assignment import TicketAssignment
from app.models.ticket_history import TicketHistory
from app.schemas.ticket import (
    AssignmentResponse,
    TicketHistoryResponse,
    TicketResponse,
)


def ticket_response(ticket: Ticket) -> TicketResponse:
    data = TicketResponse.model_validate(ticket)
    data.customer_name = ticket.customer.full_name if ticket.customer else None
    data.technician_name = (
        ticket.technician.full_name if ticket.technician else None
    )
    return data


def assignment_response(assignment: TicketAssignment) -> AssignmentResponse:
    data = AssignmentResponse.model_validate(assignment)
    data.technician_name = (
        assignment.technician.full_name if assignment.technician else None
    )
    data.ticket_title = assignment.ticket.title if assignment.ticket else None
    return data


def history_response(entry: TicketHistory) -> TicketHistoryResponse:
    data = TicketHistoryResponse.model_validate(entry)
    data.actor_name = entry.actor.full_name if entry.actor else None
    return data
