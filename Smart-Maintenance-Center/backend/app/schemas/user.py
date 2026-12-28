from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.user import TechnicianAvailability, UserRole


def _strip(value):
    return value.strip() if isinstance(value, str) else value


class UserBase(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    full_name: str = Field(min_length=2, max_length=150)

    _strip_strings = field_validator("username", "full_name", mode="before")(_strip)


class UserCreate(UserBase):
    password: str = Field(min_length=8, max_length=128)
    role: UserRole = UserRole.CUSTOMER


class UserLogin(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=8, max_length=128)
    # Role selected in the UI; when sent, the backend verifies it matches
    # the account's real role. Optional for backward compatibility.
    role: UserRole | None = None

    _strip_username = field_validator("username", mode="before")(_strip)

    @field_validator("role", mode="before")
    @classmethod
    def _normalize_role(cls, value):
        return value.strip().lower() if isinstance(value, str) else value


class UserResponse(UserBase):
    id: int
    role: UserRole
    is_active: bool
    building_number: str | None = None
    apartment_number: str | None = None
    # Technician profile (Phase 3); empty lists = generalist /
    # all buildings / no schedule restriction.
    specialties: list[str] = []
    zones: list[str] = []
    work_days: list[int] = []
    work_start: str | None = None
    work_end: str | None = None
    availability: TechnicianAvailability = TechnicianAvailability.AVAILABLE
    max_open_tickets: int | None = None
    created_at: datetime

    @field_validator("specialties", "zones", "work_days", mode="before")
    @classmethod
    def _parse_json_list(cls, value):
        if value is None:
            return []
        if isinstance(value, str):
            import json

            try:
                parsed = json.loads(value)
            except ValueError:
                return []
            return parsed if isinstance(parsed, list) else []
        return value

    model_config = ConfigDict(from_attributes=True)

    @field_validator("created_at", mode="after")
    @classmethod
    def _as_utc(cls, value):
        if isinstance(value, datetime) and value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value


class UserUpdate(BaseModel):
    username: str | None = Field(default=None, min_length=3, max_length=50)
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    password: str | None = Field(default=None, min_length=8, max_length=128)
    role: UserRole | None = None
    is_active: bool | None = None
