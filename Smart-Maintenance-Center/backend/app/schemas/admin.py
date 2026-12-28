from pydantic import BaseModel, Field, field_validator


def _strip(value):
    return value.strip() if isinstance(value, str) else value


class AdminUserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    full_name: str = Field(min_length=2, max_length=150)
    password: str = Field(min_length=12, max_length=128)

    _strip_strings = field_validator("username", "full_name", mode="before")(_strip)


class AdminCustomerCreate(AdminUserCreate):
    """Customers carry residence data entered by the admin."""

    building_number: str = Field(min_length=1, max_length=50)
    apartment_number: str = Field(min_length=1, max_length=50)

    _strip_residence = field_validator(
        "building_number", "apartment_number", mode="before"
    )(_strip)


class PasswordReset(BaseModel):
    new_password: str = Field(min_length=12, max_length=128)


class UserStatusUpdate(BaseModel):
    is_active: bool


class TechnicianWorkload(BaseModel):
    technician_id: int
    username: str
    full_name: str
    is_active: bool
    open_tickets: int
    completed_tickets: int
    rejected_assignments: int
    withdrawn_assignments: int
    rating_count: int = 0
    rating_average: float | None = None


class AdminStatsResponse(BaseModel):
    total_users: int
    active_users: int
    admins: int
    technicians: int
    active_technicians: int
    customers: int
    total_tickets: int
    tickets_by_status: dict[str, int]
    waiting_assignment: int
    open_tickets: int
    completed_tickets: int
    cancelled_tickets: int
    ratings_count: int = 0
    ratings_average: float | None = None
    total_assignments: int
    assignments_by_status: dict[str, int]
    technician_workloads: list[TechnicianWorkload]


from datetime import datetime

from app.models.ticket import TicketPriority, TicketSeverity
from app.schemas.ticket import TicketResponse


class ClassificationUpdate(BaseModel):
    """Admin edit of type/severity/priority; reason is mandatory and
    the safety floor is enforced in the service."""

    maintenance_type: str | None = Field(default=None, max_length=50)
    severity: TicketSeverity | None = None
    priority: TicketPriority | None = None
    reason: str = Field(min_length=3, max_length=1000)

    _strip_reason = field_validator("reason", mode="before")(_strip)


class BulkAssignRequest(BaseModel):
    ticket_ids: list[int] = Field(min_length=1, max_length=100)


class BulkPriorityRequest(BaseModel):
    ticket_ids: list[int] = Field(min_length=1, max_length=100)
    priority: TicketPriority
    reason: str = Field(min_length=3, max_length=1000)

    _strip_reason = field_validator("reason", mode="before")(_strip)


class BulkItemResult(BaseModel):
    ticket_id: int
    ok: bool
    technician_id: int | None = None
    error: str | None = None


class BulkResult(BaseModel):
    results: list[BulkItemResult]
    succeeded: int
    failed: int


class AdminAlertsResponse(BaseModel):
    critical_open: int
    overdue: int
    response_overdue: int
    resolution_overdue: int
    waiting_assignment: int
    escalated_now: int
    preventive_due: int = 0
    preventive_generated_now: int = 0
    queue: list[TicketResponse]


class AuditLogResponse(BaseModel):
    id: int
    actor_id: int | None = None
    actor_name: str | None = None
    action: str
    entity_type: str
    entity_id: int | None = None
    before: str | None = None
    after: str | None = None
    reason: str | None = None
    created_at: datetime


class TechnicianProfileFields(BaseModel):
    """Admin-set technician profile; empty lists mean no restriction."""

    specialties: list[str] = Field(default_factory=list, max_length=8)
    zones: list[str] = Field(default_factory=list, max_length=50)
    work_days: list[int] = Field(default_factory=list, max_length=7)
    work_start: str | None = Field(default=None, max_length=5)
    work_end: str | None = Field(default=None, max_length=5)
    availability: str = "available"
    max_open_tickets: int | None = None


class AdminTechnicianCreate(AdminUserCreate):
    profile: TechnicianProfileFields | None = None


class TechnicianProfileUpdate(TechnicianProfileFields):
    pass


class AvailabilityUpdate(BaseModel):
    availability: str = Field(max_length=20)


class ManualAssignRequest(BaseModel):
    technician_id: int
    reason: str = Field(min_length=3, max_length=1000)
    confirm_mismatch: bool = False

    _strip_reason = field_validator("reason", mode="before")(_strip)
