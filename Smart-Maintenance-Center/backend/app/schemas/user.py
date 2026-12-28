from datetime import datetime, timezone

import re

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
    phone: str | None = None
    notify_ticket_updates: bool = True
    notify_comments: bool = True
    notify_preventive: bool = True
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


_PHONE_RE = re.compile(r"^\+?[0-9][0-9 \-]{5,18}[0-9]$")


def validate_phone(value):
    """Lenient phone check: digits/+/-/spaces, 7-20 chars, >=7 digits.
    Empty string clears the phone (returns None)."""
    if value is None:
        return None
    if isinstance(value, str):
        value = value.strip()
        if not value:
            return None
    if (
        not isinstance(value, str)
        or not 7 <= len(value) <= 20
        or not _PHONE_RE.match(value)
        or sum(ch.isdigit() for ch in value) < 7
    ):
        raise ValueError("رقم الهاتف غير صالح")
    return value


class ProfileUpdate(BaseModel):
    """Self-service profile. Building/apartment are admin-set and are
    rejected here (extra="forbid"), never silently applied."""

    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    phone: str | None = Field(default=None, max_length=20)

    model_config = ConfigDict(extra="forbid")

    _strip_name = field_validator("full_name", mode="before")(_strip)
    _check_phone = field_validator("phone", mode="before")(validate_phone)


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    # Same minimum as the admin reset policy (schemas/admin.py).
    new_password: str = Field(min_length=12, max_length=128)

    model_config = ConfigDict(extra="forbid")


class NotificationPreferencesUpdate(BaseModel):
    notify_ticket_updates: bool | None = None
    notify_comments: bool | None = None
    notify_preventive: bool | None = None

    model_config = ConfigDict(extra="forbid")
