from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.user import UserRole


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
    created_at: datetime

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
