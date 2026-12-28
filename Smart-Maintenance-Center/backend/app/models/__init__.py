"""Import every model so SQLAlchemy relationships always resolve,
even when a script imports a single model module."""

from app.models.audit_log import AuditLog
from app.models.ai_conversation import (
    AiConversation,
    AiMessage,
    AiMessageSender,
)
from app.models.notification import Notification, NotificationType
from app.models.ticket import Ticket, TicketPriority, TicketSeverity, TicketStatus
from app.models.ticket_assignment import AssignmentStatus, TicketAssignment
from app.models.ticket_history import TicketEventType, TicketHistory
from app.models.user import User, UserRole

__all__ = [
    "AuditLog",
    "AiConversation",
    "AiMessage",
    "AiMessageSender",
    "AssignmentStatus",
    "Notification",
    "NotificationType",
    "Ticket",
    "TicketAssignment",
    "TicketEventType",
    "TicketHistory",
    "TicketPriority",
    "TicketSeverity",
    "TicketStatus",
    "User",
    "UserRole",
]
