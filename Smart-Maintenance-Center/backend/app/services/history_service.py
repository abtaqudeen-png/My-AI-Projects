"""Append-only ticket history recording (caller owns the transaction)."""

from sqlalchemy.orm import Session

from app.models.ticket import Ticket, TicketStatus
from app.models.ticket_history import TicketEventType, TicketHistory


def record_history(
    db: Session,
    ticket: Ticket,
    event_type: TicketEventType,
    actor_id: int | None = None,
    from_status: TicketStatus | None = None,
    to_status: TicketStatus | None = None,
    details: str | None = None,
    is_internal: bool = False,
) -> TicketHistory:
    entry = TicketHistory(
        ticket_id=ticket.id,
        actor_id=actor_id,
        event_type=event_type,
        from_status=from_status,
        to_status=to_status if to_status is not None else ticket.status,
        details=details,
        is_internal=is_internal,
    )
    db.add(entry)
    return entry
