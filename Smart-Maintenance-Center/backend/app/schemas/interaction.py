"""Schemas for phase 2 ticket interactions: comments, attachments,
customer rating and reopen."""

from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.ticket_attachment import AttachmentCategory
from app.models.ticket_comment import CommentVisibility
from app.models.user import UserRole


def _strip(value):
    return value.strip() if isinstance(value, str) else value


def _as_utc(value):
    """SQLite stores naive datetimes; all stored times are UTC."""
    if isinstance(value, datetime) and value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


class CommentCreate(BaseModel):
    body: str = Field(min_length=1, max_length=2000)
    visibility: CommentVisibility = CommentVisibility.SHARED

    model_config = ConfigDict(extra="forbid")

    _strip_body = field_validator("body", mode="before")(_strip)


class CommentResponse(BaseModel):
    id: int
    ticket_id: int
    author_id: int
    author_name: str | None = None
    author_role: UserRole | None = None
    visibility: CommentVisibility
    body: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

    _utc_times = field_validator("created_at", mode="after")(_as_utc)


class AttachmentResponse(BaseModel):
    id: int
    ticket_id: int
    uploader_id: int
    uploader_name: str | None = None
    uploader_role: UserRole | None = None
    category: AttachmentCategory
    original_filename: str
    content_type: str
    size_bytes: int
    is_image: bool = False
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

    _utc_times = field_validator("created_at", mode="after")(_as_utc)


class AttachmentListResponse(BaseModel):
    attachments: list[AttachmentResponse]
    # Honest UI hints: in demo mode the database (and therefore the
    # attachment bytes) is ephemeral until permanent storage is linked.
    demo_mode: bool = False
    max_file_bytes: int
    max_per_ticket: int


class RatingCreate(BaseModel):
    """Create or edit the rating of the current completion."""

    stars: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=1000)

    model_config = ConfigDict(extra="forbid")

    _strip_comment = field_validator("comment", mode="before")(_strip)


class RatingResponse(BaseModel):
    id: int
    ticket_id: int
    customer_id: int
    technician_id: int | None = None
    technician_name: str | None = None
    completion_number: int
    stars: int
    comment: str | None = None
    is_pre_reopen: bool = False
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

    _utc_times = field_validator(
        "created_at", "updated_at", mode="after"
    )(_as_utc)


class TicketReopen(BaseModel):
    reason: str = Field(min_length=3, max_length=1000)

    model_config = ConfigDict(extra="forbid")

    _strip_reason = field_validator("reason", mode="before")(_strip)
