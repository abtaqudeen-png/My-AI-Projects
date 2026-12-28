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
from app.models.ticket_attachment import AttachmentCategory, TicketAttachment
from app.models.ticket_comment import CommentVisibility, TicketComment
from app.models.ticket_history import TicketEventType, TicketHistory
from app.models.ticket_rating import TicketRating
from app.models.user import User, UserRole

__all__ = [
    "AttachmentCategory",
    "AuditLog",
    "CommentVisibility",
    "AiConversation",
    "AiMessage",
    "AiMessageSender",
    "AssignmentStatus",
    "Notification",
    "NotificationType",
    "Ticket",
    "TicketAssignment",
    "TicketAttachment",
    "TicketComment",
    "TicketEventType",
    "TicketHistory",
    "TicketPriority",
    "TicketRating",
    "TicketSeverity",
    "TicketStatus",
    "User",
    "UserRole",
]
