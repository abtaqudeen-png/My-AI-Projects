"""SLA deadlines, overdue computation and time escalation.

There is no background scheduler on the serverless deployment, so
escalation checks run opportunistically when an admin opens the
alerts/stats views, or via the protected ``POST /api/admin/sla/check``
endpoint (which an external cron can call). Each escalation level is
notified to admins exactly once per ticket: the highest notified
level is persisted on the ticket.
"""

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.notification import NotificationType
from app.models.ticket import Ticket, TicketPriority, TicketStatus
from app.models.ticket_history import TicketEventType
from app.services import notification_service
from app.services.audit_service import record_audit
from app.services.history_service import record_history
from app.services.transactions import write_transaction

OPEN_STATUSES = (
    TicketStatus.NEW,
    TicketStatus.ASSIGNED,
    TicketStatus.ACCEPTED,
    TicketStatus.IN_PROGRESS,
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _aware(value: datetime | None) -> datetime | None:
    if value is not None and value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def sla_windows(priority: TicketPriority) -> tuple[timedelta, timedelta]:
    """(response window, resolution window) for a priority."""
    table = {
        TicketPriority.URGENT: (
            settings.SLA_URGENT_RESPONSE_MINUTES,
            settings.SLA_URGENT_RESOLUTION_MINUTES,
        ),
        TicketPriority.HIGH: (
            settings.SLA_HIGH_RESPONSE_MINUTES,
            settings.SLA_HIGH_RESOLUTION_MINUTES,
        ),
        TicketPriority.NORMAL: (
            settings.SLA_NORMAL_RESPONSE_MINUTES,
            settings.SLA_NORMAL_RESOLUTION_MINUTES,
        ),
        TicketPriority.LOW: (
            settings.SLA_LOW_RESPONSE_MINUTES,
            settings.SLA_LOW_RESOLUTION_MINUTES,
        ),
    }
    response, resolution = table[priority]
    return timedelta(minutes=response), timedelta(minutes=resolution)


def apply_sla_deadlines(ticket: Ticket, base: datetime) -> None:
    """Set deadlines from the ticket's priority, counted from ``base``
    (creation time, so an admin priority raise can make a ticket
    immediately overdue instead of granting a fresh window)."""
    response, resolution = sla_windows(ticket.priority)
    base = _aware(base)
    ticket.response_due_at = base + response
    ticket.resolution_due_at = base + resolution


def ensure_sla_deadlines(ticket: Ticket) -> None:
    """Backfill deadlines for tickets created before SLA existed."""
    if ticket.response_due_at is None or ticket.resolution_due_at is None:
        apply_sla_deadlines(ticket, ticket.created_at or _now())


def computed_escalation_level(ticket: Ticket, now: datetime) -> int:
    if ticket.status not in OPEN_STATUSES:
        return 0
    ensure_sla_deadlines(ticket)
    response_due = _aware(ticket.response_due_at)
    resolution_due = _aware(ticket.resolution_due_at)
    if resolution_due is not None and now > resolution_due:
        _, resolution_window = sla_windows(ticket.priority)
        if now > resolution_due + resolution_window:
            return 3
        return 2
    if (
        ticket.responded_at is None
        and response_due is not None
        and now > response_due
    ):
        return 1
    return 0


def sla_state(ticket: Ticket, now: datetime | None = None) -> dict:
    """Computed SLA view for serializers (never stored)."""
    now = now or _now()
    ensure_sla_deadlines(ticket)
    level = computed_escalation_level(ticket, now)
    if ticket.status == TicketStatus.COMPLETED:
        state = "met" if (
            ticket.completed_at is not None
            and _aware(ticket.completed_at) <= _aware(ticket.resolution_due_at)
        ) else "breached"
    elif ticket.status == TicketStatus.CANCELLED:
        state = "cancelled"
    elif level >= 2:
        state = "resolution_overdue"
    elif level == 1:
        state = "response_overdue"
    else:
        state = "on_track"
    return {
        "sla_state": state,
        "is_overdue": level > 0,
        "escalation_level": level,
    }


_LEVEL_TEXT = {
    1: "تجاوز مهلة الاستجابة",
    2: "تجاوز مهلة الإصلاح",
    3: "تجاوز مهلة الإصلاح بضعف المدة",
}


def run_escalation_check(db: Session, now: datetime | None = None) -> int:
    """Notify admins once per newly reached escalation level.

    Returns how many tickets escalated in this check. Safe to call on
    every admin read: already-notified levels are skipped.
    """
    now = now or _now()
    candidate_ids = [
        ticket_id
        for (ticket_id,) in db.query(Ticket.id)
        .filter(Ticket.status.in_(OPEN_STATUSES))
        .all()
    ]
    db.rollback()  # end read txn before write locks
    escalated = 0
    for ticket_id in candidate_ids:
        with write_transaction(db):
            ticket = db.get(Ticket, ticket_id)
            if ticket is None or ticket.status not in OPEN_STATUSES:
                continue
            level = computed_escalation_level(ticket, now)
            if level <= (ticket.sla_escalation_level or 0):
                continue
            previous = ticket.sla_escalation_level or 0
            ticket.sla_escalation_level = level
            ticket.sla_escalated_at = now
            db.flush()
            text = _LEVEL_TEXT[level]
            record_history(
                db, ticket, TicketEventType.SLA_ESCALATED,
                actor_id=None,
                details=f"تصعيد SLA (مستوى {level}): {text}",
            )
            record_audit(
                db, actor_id=None, action="ticket.sla_escalated",
                entity_type="ticket", entity_id=ticket.id,
                before={"sla_escalation_level": previous},
                after={"sla_escalation_level": level},
                reason=text,
            )
            notification_service.notify_admins(
                db, NotificationType.SLA_ESCALATED,
                f"تصعيد SLA: بلاغ {text}",
                f"البلاغ رقم {ticket.id} «{ticket.title}» {text} "
                f"(مستوى التصعيد {level}) ويحتاج تدخل الإدارة.",
                ticket_id=ticket.id,
            )
            escalated += 1
    return escalated
