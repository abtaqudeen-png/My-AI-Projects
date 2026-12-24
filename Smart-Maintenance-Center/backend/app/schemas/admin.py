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
    total_assignments: int
    assignments_by_status: dict[str, int]
    technician_workloads: list[TechnicianWorkload]
