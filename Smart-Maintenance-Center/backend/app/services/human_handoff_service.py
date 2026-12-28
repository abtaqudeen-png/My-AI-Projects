"""Human handoff (طلب تحدث مع موظف).

Honest escalation, not a fake live chat: the request is persisted,
admins are notified, and an audit entry is recorded; staff follow up
through the customer's ticket / notifications. Repeat requests from
the same customer within 10 minutes return the existing request
(``deduplicated: true``) without re-notifying admins.
"""

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.human_handoff import HumanHandoffRequest
from app.models.notification import NotificationType
from app.models.ticket import Ticket
from app.models.user import User
from app.services import notification_service
from app.services.audit_service import record_audit
from app.services.errors import ServiceError
from app.services.transactions import write_transaction

HANDOFF_MESSAGE = (
    "تم إرسال طلبك للإدارة وسيتواصلون معك عبر بلاغك أو الإشعارات"
)
DEDUPE_WINDOW = timedelta(minutes=10)


def _aware(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _result(row: HumanHandoffRequest, deduplicated: bool) -> dict:
    return {
        "id": row.id,
        "message": HANDOFF_MESSAGE,
        "ticket_id": row.ticket_id,
        "created_at": _aware(row.created_at),
        "deduplicated": deduplicated,
    }


def request_handoff(
    db: Session, customer: User, message: str | None,
    ticket_id: int | None,
) -> dict:
    message = (message or "").strip() or None
    with write_transaction(db):
        actor = db.get(User, customer.id)
        if ticket_id is not None:
            ticket = db.get(Ticket, ticket_id)
            if ticket is None or ticket.customer_id != actor.id:
                raise ServiceError(404, "البلاغ غير موجود")
        latest = (
            db.query(HumanHandoffRequest)
            .filter(HumanHandoffRequest.customer_id == actor.id)
            .order_by(HumanHandoffRequest.id.desc())
            .first()
        )
        now = datetime.now(timezone.utc)
        if latest is not None and _aware(latest.created_at) is not None:
            if now - _aware(latest.created_at) < DEDUPE_WINDOW:
                return _result(latest, deduplicated=True)
        row = HumanHandoffRequest(
            customer_id=actor.id, ticket_id=ticket_id, message=message,
            status="open", created_at=now,
        )
        db.add(row)
        db.flush()
        record_audit(
            db, actor_id=actor.id, action="human_handoff_requested",
            entity_type="human_handoff", entity_id=row.id,
            after={
                "ticket_id": ticket_id,
                "has_message": message is not None,
            },
        )
        text = f"طلب العميل {actor.full_name} التحدث مع موظف."
        if ticket_id is not None:
            text += f" بخصوص البلاغ رقم {ticket_id}."
        if message:
            text += f" رسالته: {message}"
        notification_service.notify_admins(
            db, NotificationType.HUMAN_HANDOFF,
            "طلب تحدث مع موظف", text, ticket_id=ticket_id,
        )
        return _result(row, deduplicated=False)
