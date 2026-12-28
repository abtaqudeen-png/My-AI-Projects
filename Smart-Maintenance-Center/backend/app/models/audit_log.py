from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.database import Base


class AuditLog(Base):
    """Append-only audit trail: who changed what, and when.

    ``before``/``after`` are JSON text snapshots of only the changed
    fields. Passwords, tokens and secrets are never recorded; a
    password reset is logged as an event with no values.
    """

    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    actor_id = Column(
        Integer, ForeignKey("users.id"), nullable=True, index=True
    )
    action = Column(String(80), nullable=False, index=True)
    entity_type = Column(String(40), nullable=False, index=True)
    entity_id = Column(Integer, nullable=True, index=True)
    before = Column(Text, nullable=True)
    after = Column(Text, nullable=True)
    reason = Column(Text, nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )

    actor = relationship("User", foreign_keys="AuditLog.actor_id")
