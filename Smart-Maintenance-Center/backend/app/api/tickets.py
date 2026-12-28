from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.auth import get_current_user
from app.api.serializers import (
    assignment_response,
    history_response,
    ticket_response,
)
from app.core.permissions import (
    get_current_admin,
    get_current_customer,
    get_current_technician,
)
from app.db.database import get_db
from app.models.ticket import TicketPriority, TicketSeverity, TicketStatus
from app.models.user import User
from app.schemas.ticket import (
    ArrivalUpdate,
    AssignmentResponse,
    ConversationRequest,
    ConversationResponse,
    TicketAnalysisResponse,
    TicketAnalyzeRequest,
    TicketCancel,
    TicketCreate,
    TicketHistoryResponse,
    TicketReassign,
    TicketReject,
    TicketResponse,
    TicketWithdraw,
)
from app.services import ticket_service
from app.services.errors import ServiceError

router = APIRouter(prefix="/tickets", tags=["Tickets"])


def _call(func, *args, **kwargs):
    try:
        return func(*args, **kwargs)
    except ServiceError as error:
        raise HTTPException(status_code=error.status_code, detail=error.detail)


@router.post(
    "", response_model=TicketResponse, status_code=status.HTTP_201_CREATED
)
def create_ticket(
    data: TicketCreate,
    db: Session = Depends(get_db),
    customer: User = Depends(get_current_customer),
):
    ticket = _call(ticket_service.create_ticket, db, customer.id, data)
    return ticket_response(ticket)


@router.post("/analyze", response_model=TicketAnalysisResponse)
def analyze_ticket(
    data: TicketAnalyzeRequest,
    db: Session = Depends(get_db),
    customer: User = Depends(get_current_customer),
):
    """Review step: summary only, no ordinary ticket is created.
    Critical cases escalate immediately inside the service."""
    return _call(
        ticket_service.analyze_ticket, db, customer.id, data.description
    )


@router.post("/conversation", response_model=ConversationResponse)
def converse_ticket(
    data: ConversationRequest,
    db: Session = Depends(get_db),
    customer: User = Depends(get_current_customer),
):
    """Guided rule-based conversation (system rules, not AI)."""
    return _call(
        ticket_service.converse_ticket, db, customer.id, data.messages
    )


@router.get("", response_model=list[TicketResponse])
def list_tickets(
    status_filter: TicketStatus | None = Query(default=None, alias="status"),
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
    sort: str = Query(default="newest", pattern="^(newest|urgency)$"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    tickets = ticket_service.list_tickets(
        db, current_user, status=status_filter, limit=limit, offset=offset,
        severity=severity, priority=priority,
        maintenance_type=maintenance_type, technician_id=technician_id,
        building_number=building_number,
        apartment_number=apartment_number, date_from=date_from,
        date_to=date_to, critical_only=critical_only,
        overdue_only=overdue_only, search=search, sort=sort,
    )
    return [ticket_response(ticket) for ticket in tickets]


@router.get("/{ticket_id}", response_model=TicketResponse)
def get_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ticket = _call(
        ticket_service.get_visible_ticket, db, current_user, ticket_id
    )
    return ticket_response(ticket)


@router.get("/{ticket_id}/history", response_model=list[TicketHistoryResponse])
def get_ticket_history(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    entries = _call(
        ticket_service.get_ticket_history, db, current_user, ticket_id
    )
    return [history_response(entry) for entry in entries]


@router.get("/{ticket_id}/assignments", response_model=list[AssignmentResponse])
def get_ticket_assignments(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    assignments = _call(
        ticket_service.get_ticket_assignments, db, current_user, ticket_id
    )
    return [assignment_response(item) for item in assignments]


@router.post("/{ticket_id}/accept", response_model=TicketResponse)
def accept_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    technician: User = Depends(get_current_technician),
):
    ticket = _call(ticket_service.accept_ticket, db, ticket_id, technician.id)
    return ticket_response(ticket)


@router.post("/{ticket_id}/reject", response_model=TicketResponse)
def reject_ticket(
    ticket_id: int,
    data: TicketReject,
    db: Session = Depends(get_db),
    technician: User = Depends(get_current_technician),
):
    ticket = _call(
        ticket_service.reject_ticket, db, ticket_id, technician.id, data.reason
    )
    return ticket_response(ticket)


@router.post("/{ticket_id}/withdraw", response_model=TicketResponse)
def withdraw_ticket(
    ticket_id: int,
    data: TicketWithdraw,
    db: Session = Depends(get_db),
    technician: User = Depends(get_current_technician),
):
    ticket = _call(
        ticket_service.withdraw_ticket,
        db, ticket_id, technician.id, data.reason,
    )
    return ticket_response(ticket)


@router.post("/{ticket_id}/arrival", response_model=TicketResponse)
def set_arrival(
    ticket_id: int,
    data: ArrivalUpdate,
    db: Session = Depends(get_db),
    technician: User = Depends(get_current_technician),
):
    ticket = _call(
        ticket_service.set_arrival, db, ticket_id, technician.id, data.arrival_at
    )
    return ticket_response(ticket)


@router.post("/{ticket_id}/start", response_model=TicketResponse)
def start_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    technician: User = Depends(get_current_technician),
):
    ticket = _call(ticket_service.start_ticket, db, ticket_id, technician.id)
    return ticket_response(ticket)


@router.post("/{ticket_id}/complete", response_model=TicketResponse)
def complete_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    technician: User = Depends(get_current_technician),
):
    ticket = _call(ticket_service.complete_ticket, db, ticket_id, technician.id)
    return ticket_response(ticket)


@router.post("/{ticket_id}/cancel", response_model=TicketResponse)
def cancel_ticket(
    ticket_id: int,
    data: TicketCancel,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Ownership/role rules live in the service (customer owner or admin).
    ticket = _call(
        ticket_service.cancel_ticket, db, ticket_id, current_user.id, data.reason
    )
    return ticket_response(ticket)


@router.post("/{ticket_id}/assign", response_model=TicketResponse)
def admin_assign_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    ticket = _call(ticket_service.admin_assign_ticket, db, ticket_id, admin.id)
    return ticket_response(ticket)


@router.post("/{ticket_id}/reassign", response_model=TicketResponse)
def admin_reassign_ticket(
    ticket_id: int,
    data: TicketReassign,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    ticket = _call(
        ticket_service.admin_reassign_ticket,
        db, ticket_id, admin.id, data.reason,
    )
    return ticket_response(ticket)
