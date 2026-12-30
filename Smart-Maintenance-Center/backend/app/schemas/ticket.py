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


class TicketAnalyzeRequest(BaseModel):
    """Manual flow step 1: description only. Classification fields sent
    by a client are rejected (extra="forbid"), never trusted."""

    description: str = Field(min_length=5, max_length=5000)

    model_config = ConfigDict(extra="forbid")

    _strip_description = field_validator("description", mode="before")(_strip)


class TicketCreate(BaseModel):
    """Manual/conversation flow step 2: the customer confirms the
    reviewed summary. Type/severity/priority/building/apartment are
    derived server-side; sending them is rejected."""

    description: str = Field(min_length=5, max_length=5000)
    confirmed: bool = False
    # Optional preferred visit time/note (informational only; never
    # affects SLA/matching/safety). Future times only (small grace).
    preferred_visit_at: datetime | None = None
    preferred_visit_note: str | None = Field(default=None, max_length=500)

    model_config = ConfigDict(extra="forbid")

    _strip_description = field_validator("description", mode="before")(_strip)
    _strip_note = field_validator("preferred_visit_note", mode="before")(_strip)


class TicketAnalysisResponse(BaseModel):
    """Unified pre-send summary shown to the customer for review."""

    description: str
    maintenance_type: str
    severity: TicketSeverity
    priority: TicketPriority
    fault_location: str | None = None
    started_since: str | None = None
    building_number: str | None = None
    apartment_number: str | None = None
    is_emergency: bool = False
    safety_instructions: list[str] = []
    emergency_id: int | None = None
    clarifying_question: str | None = None
    engine: str = "system_rules"
    # Experimental ML suggestion (display only; rules stay authoritative).
    ml_category: str | None = None
    ml_category_ar: str | None = None
    ml_confidence: float | None = None
    ml_low_confidence: bool | None = None
    ml_model_version: str | None = None


class ConversationRequest(BaseModel):
    """Guided rule-based conversation: the client resends the
    customer's own messages so context is kept without repeating
    questions. This is system rules, not AI."""

    messages: list[str] = Field(min_length=1, max_length=20)

    model_config = ConfigDict(extra="forbid")


class ConversationResponse(BaseModel):
    reply: str
    ready_to_confirm: bool
    summary: TicketAnalysisResponse


class TicketResponse(BaseModel):
    id: int
    title: str
    description: str
    maintenance_type: str
    building_number: str
    apartment_number: str
    severity: TicketSeverity
    priority: TicketPriority
    fault_location: str | None = None
    started_since: str | None = None
    status: TicketStatus
    customer_id: int
    customer_name: str | None = None
    technician_id: int | None = None
    technician_name: str | None = None
    preferred_visit_at: datetime | None = None
    preferred_visit_note: str | None = None
    arrival_at: datetime | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    cancellation_reason: str | None = None
    waiting_reason: str | None = None
    cancelled_at: datetime | None = None
    reopen_count: int = 0
    reopened_at: datetime | None = None
    last_reopen_reason: str | None = None
    completion_count: int = 0
    severity_floor: TicketSeverity = TicketSeverity.LOW
    classification_source: str = "system_rules"
    source: str = "customer"
    preventive_plan_id: int | None = None
    cost_visible_to_customer: bool = False
    rules_category: str | None = None
    ml_category: str | None = None
    ml_category_ar: str | None = None
    ml_confidence: float | None = None
    ml_low_confidence: bool | None = None
    ml_model_version: str | None = None
    ml_final_label: str | None = None
    response_due_at: datetime | None = None
    resolution_due_at: datetime | None = None
    responded_at: datetime | None = None
    sla_escalation_level: int = 0
    sla_state: str = "on_track"
    is_overdue: bool = False
    escalation_level: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

    _utc_times = field_validator(
        "preferred_visit_at",
        "arrival_at", "started_at", "completed_at", "cancelled_at",
        "reopened_at",
        "response_due_at", "resolution_due_at", "responded_at",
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
    # Ticket context filled by the serializer so the admin log shows
    # whose ticket this is and where the work stands, not just the
    # assignment attempt itself.
    customer_name: str | None = None
    ticket_status: TicketStatus | None = None
    ticket_created_at: datetime | None = None
    preferred_visit_at: datetime | None = None
    completed_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)

    _utc_times = field_validator(
        "assigned_at", "responded_at", "closed_at",
        "ticket_created_at", "preferred_visit_at", "completed_at",
        mode="after",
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


class DuplicateCheckRequest(BaseModel):
    description: str = Field(min_length=5, max_length=5000)
    maintenance_type: str | None = Field(default=None, max_length=50)

    model_config = ConfigDict(extra="forbid")

    _strip_description = field_validator("description", mode="before")(_strip)


class DuplicateTicketItem(BaseModel):
    id: int
    title: str
    status: TicketStatus
    maintenance_type: str
    created_at: datetime
    similarity: float

    _utc_times = field_validator("created_at", mode="after")(_as_utc)


class DuplicateCheckResponse(BaseModel):
    duplicates: list[DuplicateTicketItem] = []


class RescheduleRequest(BaseModel):
    preferred_visit_at: datetime
    note: str | None = Field(default=None, max_length=500)
    # Accepted alias for note.
    preferred_visit_note: str | None = Field(default=None, max_length=500)

    model_config = ConfigDict(extra="forbid")

    _strip_notes = field_validator(
        "note", "preferred_visit_note", mode="before"
    )(_strip)
