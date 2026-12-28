import enum

from sqlalchemy import (
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.database import Base


class AttachmentCategory(str, enum.Enum):
    BEFORE = "before"  # قبل الإصلاح
    AFTER = "after"  # بعد الإصلاح
    OTHER = "other"  # أخرى


class TicketAttachment(Base):
    """A before/after/other attachment on a ticket.

    Storage is abstracted (see app.services.attachment_storage): the
    default backend keeps the bytes in ``data`` (database blob), which
    makes the ephemeral demo work with no extra service. A future
    external object-storage backend would keep ``data`` null and fill
    ``storage_key`` instead, without any API/UI change. There are no
    public URLs either way: bytes are only served through the
    authenticated download endpoint after ticket-visibility checks.
    """

    __tablename__ = "ticket_attachments"

    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(
        Integer, ForeignKey("tickets.id"), nullable=False, index=True
    )
    uploader_id = Column(
        Integer, ForeignKey("users.id"), nullable=False, index=True
    )
    category = Column(
        Enum(AttachmentCategory, native_enum=False),
        nullable=False,
        default=AttachmentCategory.OTHER,
    )
    # Sanitized display name from the uploader (never used as a path).
    original_filename = Column(String(200), nullable=False)
    # Generated safe name used in Content-Disposition.
    stored_filename = Column(String(120), nullable=False)
    # Detected from magic bytes, never trusted from the client.
    content_type = Column(String(100), nullable=False)
    size_bytes = Column(Integer, nullable=False)
    storage_backend = Column(
        String(30), nullable=False, default="database"
    )
    storage_key = Column(String(500), nullable=True)
    data = Column(LargeBinary, nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    ticket = relationship("Ticket", back_populates="attachments")
    uploader = relationship(
        "User", foreign_keys="TicketAttachment.uploader_id"
    )
