"""Response serializers that add human-readable names to ORM rows."""

from datetime import timezone


def _utc(value):
    """SQLite returns naive datetimes; stored times are UTC. Fields
    assigned after model validation skip its UTC validator, so mark
    them here to keep the same wire format as validated fields."""
    if value is not None and value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value

from app.models.ticket import Ticket
from app.models.ticket_assignment import TicketAssignment
from app.models.ticket_history import TicketHistory
from app.schemas.ticket import (
    AssignmentResponse,
    TicketHistoryResponse,
    TicketResponse,
)


def ticket_response(ticket: Ticket) -> TicketResponse:
    from app.services import sla_service

    sla_service.ensure_sla_deadlines(ticket)
    data = TicketResponse.model_validate(ticket)
    state = sla_service.sla_state(ticket)
    data.sla_state = state["sla_state"]
    data.is_overdue = state["is_overdue"]
    data.escalation_level = state["escalation_level"]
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
    ticket = assignment.ticket
    if ticket is not None:
        data.customer_name = (
            ticket.customer.full_name if ticket.customer else None
        )
        data.ticket_status = ticket.status
        data.ticket_created_at = _utc(ticket.created_at)
        data.preferred_visit_at = _utc(ticket.preferred_visit_at)
        data.completed_at = _utc(ticket.completed_at)
    return data


def history_response(entry: TicketHistory) -> TicketHistoryResponse:
    data = TicketHistoryResponse.model_validate(entry)
    data.actor_name = entry.actor.full_name if entry.actor else None
    return data


def comment_response(comment) -> "CommentResponse":
    from app.schemas.interaction import CommentResponse

    data = CommentResponse.model_validate(comment)
    if comment.author:
        data.author_name = comment.author.full_name
        data.author_role = comment.author.role
    return data


def attachment_response(attachment) -> "AttachmentResponse":
    from app.schemas.interaction import AttachmentResponse

    data = AttachmentResponse.model_validate(attachment)
    data.is_image = attachment.content_type.startswith("image/")
    if attachment.uploader:
        data.uploader_name = attachment.uploader.full_name
        data.uploader_role = attachment.uploader.role
    return data


def rating_response(rating) -> "RatingResponse":
    from app.schemas.interaction import RatingResponse

    data = RatingResponse.model_validate(rating)
    if rating.technician:
        data.technician_name = rating.technician.full_name
    return data
