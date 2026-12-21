"""Reserved storage for the future customer <-> AI assistant chat.

These tables exist so the AI phase can be plugged in without redesigning
the database or the UI. Nothing writes to them yet: the assistant is not
enabled, has no provider and no API key (see ``app/ai/``).

Isolation rule for the future implementation: a conversation belongs to
exactly one customer (``customer_id``) and every read/write must be
scoped by the authenticated customer's id, exactly like tickets and
notifications. ``ticket_id`` optionally links a conversation to one of
that customer's tickets.
"""

import enum

from sqlalchemy import (
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.database import Base


class AiMessageSender(str, enum.Enum):
    CUSTOMER = "customer"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class AiConversation(Base):
    __tablename__ = "ai_conversations"

    id = Column(Integer, primary_key=True, index=True)

    customer_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )

    # Optional link to one of the customer's own tickets.
    ticket_id = Column(
        Integer,
        ForeignKey("tickets.id"),
        nullable=True,
        index=True,
    )

    title = Column(String(200), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    customer = relationship("User", foreign_keys="AiConversation.customer_id")
    ticket = relationship("Ticket", foreign_keys="AiConversation.ticket_id")
    messages = relationship(
        "AiMessage",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="AiMessage.id",
    )


class AiMessage(Base):
    __tablename__ = "ai_messages"

    id = Column(Integer, primary_key=True, index=True)

    conversation_id = Column(
        Integer,
        ForeignKey("ai_conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    sender = Column(
        Enum(AiMessageSender, native_enum=False),
        nullable=False,
    )

    content = Column(Text, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    conversation = relationship("AiConversation", back_populates="messages")
