from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, field_validator

from app.models.notification import NotificationType


class NotificationResponse(BaseModel):
    id: int
    user_id: int
    ticket_id: int | None = None
    type: NotificationType
    title: str
    message: str
    is_read: bool
    created_at: datetime
    read_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)

    @field_validator("created_at", "read_at", mode="after")
    @classmethod
    def _as_utc(cls, value):
        if isinstance(value, datetime) and value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value


class UnreadCountResponse(BaseModel):
    unread_count: int


class MarkAllReadResponse(BaseModel):
    marked_read: int
