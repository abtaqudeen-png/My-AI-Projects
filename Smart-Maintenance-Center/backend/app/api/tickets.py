from datetime import datetime

from urllib.parse import quote

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Response,
    UploadFile,
    status,
)
from sqlalchemy.orm import Session

from app.api.auth import get_current_user
from app.api.serializers import (
    assignment_response,
    attachment_response,
    comment_response,
    history_response,
    rating_response,
    ticket_response,
)
from app.core.config import settings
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
    DuplicateCheckRequest,
    DuplicateCheckResponse,
    RescheduleRequest,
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
from app.models.ticket_attachment import AttachmentCategory
from app.schemas.interaction import (
    AttachmentListResponse,
    AttachmentResponse,
    CommentCreate,
    CommentResponse,
    RatingCreate,
    RatingResponse,
    TicketReopen,
)
from app.services import interaction_service, ticket_service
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


@router.post("/duplicate-check", response_model=DuplicateCheckResponse)
def duplicate_check(
    data: DuplicateCheckRequest,
    db: Session = Depends(get_db),
    customer: User = Depends(get_current_customer),
):
    """Advisory possible-duplicate check over the customer's own open
    tickets; creates nothing."""
    duplicates = ticket_service.check_duplicates(
        db, customer.id, data.description, data.maintenance_type
    )
    return DuplicateCheckResponse(duplicates=duplicates)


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
    sort: str = Query(default="newest", pattern="^(newest|priority|urgency)$"),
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


@router.post(
    "/{ticket_id}/reschedule-request", response_model=TicketResponse
)
def reschedule_request(
    ticket_id: int,
    data: RescheduleRequest,
    db: Session = Depends(get_db),
    customer: User = Depends(get_current_customer),
):
    ticket = _call(
        ticket_service.request_reschedule, db, customer.id, ticket_id, data
    )
    return ticket_response(ticket)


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


# ---------------------------------------------------------------------------
# Phase 2: comments, attachments, rating, reopen. Visibility is the
# same as ticket visibility and is enforced in the services.
# ---------------------------------------------------------------------------

@router.get(
    "/{ticket_id}/comments", response_model=list[CommentResponse]
)
def list_ticket_comments(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    comments = _call(
        interaction_service.list_comments, db, current_user, ticket_id
    )
    return [comment_response(comment) for comment in comments]


@router.post(
    "/{ticket_id}/comments",
    response_model=CommentResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_ticket_comment(
    ticket_id: int,
    data: CommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    comment = _call(
        interaction_service.add_comment,
        db, current_user, ticket_id, data.body, data.visibility,
    )
    return comment_response(comment)


@router.get(
    "/{ticket_id}/attachments", response_model=AttachmentListResponse
)
def list_ticket_attachments(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    attachments = _call(
        interaction_service.list_attachments, db, current_user, ticket_id
    )
    return AttachmentListResponse(
        attachments=[
            attachment_response(attachment) for attachment in attachments
        ],
        demo_mode=settings.DEMO_MODE,
        max_file_bytes=settings.ATTACHMENT_MAX_BYTES,
        max_per_ticket=settings.ATTACHMENT_MAX_PER_TICKET,
    )


@router.post(
    "/{ticket_id}/attachments",
    response_model=AttachmentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_ticket_attachment(
    ticket_id: int,
    file: UploadFile = File(...),
    category: AttachmentCategory = Form(AttachmentCategory.OTHER),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Read at most cap+1 bytes so an oversized upload is rejected
    # without buffering an unbounded file.
    data = await file.read(settings.ATTACHMENT_MAX_BYTES + 1)
    attachment = _call(
        interaction_service.add_attachment,
        db, current_user, ticket_id,
        category=category, filename=file.filename, data=data,
    )
    return attachment_response(attachment)


@router.get("/{ticket_id}/attachments/{attachment_id}/download")
def download_ticket_attachment(
    ticket_id: int,
    attachment_id: int,
    inline: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Authenticated download/view only; no public URLs."""
    attachment, data = _call(
        interaction_service.download_attachment,
        db, current_user, ticket_id, attachment_id,
    )
    disposition = "inline" if inline else "attachment"
    filename = quote(attachment.original_filename)
    return Response(
        content=data,
        media_type=attachment.content_type,
        headers={
            "Content-Disposition": (
                f"{disposition}; filename=\"{attachment.stored_filename}\"; "
                f"filename*=UTF-8''{filename}"
            ),
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, no-store",
        },
    )


@router.delete(
    "/{ticket_id}/attachments/{attachment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_ticket_attachment(
    ticket_id: int,
    attachment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _call(
        interaction_service.delete_attachment,
        db, current_user, ticket_id, attachment_id,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{ticket_id}/ratings", response_model=list[RatingResponse])
def list_ticket_ratings(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ratings = _call(
        interaction_service.list_ratings, db, current_user, ticket_id
    )
    return [rating_response(rating) for rating in ratings]


@router.post("/{ticket_id}/rating", response_model=RatingResponse)
def rate_ticket(
    ticket_id: int,
    data: RatingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rating = _call(
        interaction_service.rate_ticket,
        db, current_user, ticket_id, data.stars, data.comment,
    )
    return rating_response(rating)


@router.post("/{ticket_id}/reopen", response_model=TicketResponse)
def reopen_ticket(
    ticket_id: int,
    data: TicketReopen,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ticket = _call(
        ticket_service.reopen_ticket,
        db, ticket_id, current_user.id, data.reason,
    )
    return ticket_response(ticket)
