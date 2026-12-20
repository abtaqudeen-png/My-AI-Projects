from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.ticket import TicketPriority, TicketSeverity, TicketStatus
from app.models.ticket_assignment import AssignmentStatus
from app.models.ticket_history import TicketEventType


def _strip(value):
    return value.strip() if isinstance(value, str) else value


def _as_utc(value):
    """SQLite stores naive datetimes; all stored times are UTC."""
    if isinstance(value, datetime) and value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


class TicketCreate(BaseModel):
    title: str = Field(min_length=3, max_length=150)
    description: str = Field(min_length=5, max_length=5000)
    maintenance_type: str = Field(min_length=2, max_length=50)
    building_number: str = Field(min_length=1, max_length=50)
    apartment_number: str = Field(min_length=1, max_length=50)
    severity: TicketSeverity = TicketSeverity.MEDIUM
    priority: TicketPriority = TicketPriority.NORMAL

    _strip_strings = field_validator(
        "title", "description", "maintenance_type",
        "building_number", "apartment_number", mode="before",
    )(_strip)


class TicketResponse(BaseModel):
    id: int
    title: str
    description: str
    maintenance_type: str
    building_number: str
    apartment_number: str
    severity: TicketSeverity
    priority: TicketPriority
    status: TicketStatus
    customer_id: int
    customer_name: str | None = None
    technician_id: int | None = None
    technician_name: str | None = None
    arrival_at: datetime | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    cancellation_reason: str | None = None
    cancelled_at: datetime | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

    _utc_times = field_validator(
        "arrival_at", "started_at", "completed_at", "cancelled_at",
        "created_at", "updated_at", mode="after",
    )(_as_utc)


class ReasonRequest(BaseModel):
    reason: str = Field(min_length=3, max_length=1000)

    _strip_reason = field_validator("reason", mode="before")(_strip)


# Kept names from the original schema module.
class TicketAccept(BaseModel):
    pass


class TicketReject(ReasonRequest):
    pass


class TicketWithdraw(ReasonRequest):
    pass


class TicketCancel(ReasonRequest):
    pass


class TicketReassign(BaseModel):
    reason: str = Field(
        default="إعادة إسناد من الإدارة", min_length=3, max_length=1000
    )

    _strip_reason = field_validator("reason", mode="before")(_strip)


class ArrivalUpdate(BaseModel):
    arrival_at: datetime


class AssignmentResponse(BaseModel):
    id: int
    ticket_id: int
    ticket_title: str | None = None
    technician_id: int
    technician_name: str | None = None
    status: AssignmentStatus
    response_reason: str | None = None
    assigned_at: datetime
    responded_at: datetime | None = None
    closed_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)

    _utc_times = field_validator(
        "assigned_at", "responded_at", "closed_at", mode="after"
    )(_as_utc)


class TicketHistoryResponse(BaseModel):
    id: int
    ticket_id: int
    actor_id: int | None = None
    actor_name: str | None = None
    event_type: TicketEventType
    from_status: TicketStatus | None = None
    to_status: TicketStatus | None = None
    details: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

    _utc_times = field_validator("created_at", mode="after")(_as_utc)
