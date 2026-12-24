"""Immediate escalation of critical safety cases.

Runs the moment analysis detects a critical case -- before any
customer confirmation and without creating an ordinary ticket. The
event is persisted and every active admin is notified in the same
transaction. Re-analyzing the same description reuses the existing
unresolved event instead of duplicating the escalation.
"""

from sqlalchemy.orm import Session

from app.models.emergency import EmergencyEvent, EmergencyStatus
from app.models.notification import NotificationType
from app.models.user import User
from app.services import notification_service
from app.services.analysis_service import AnalysisResult
from app.services.transactions import write_transaction


def escalate_if_critical(
    db: Session, customer: User, analysis: AnalysisResult
) -> EmergencyEvent | None:
    if not analysis.is_emergency:
        return None
    with write_transaction(db):
        existing = (
            db.query(EmergencyEvent)
            .filter(
                EmergencyEvent.customer_id == customer.id,
                EmergencyEvent.description == analysis.description,
                EmergencyEvent.status == EmergencyStatus.ESCALATED,
            )
            .order_by(EmergencyEvent.id.desc())
            .first()
        )
        if existing is not None:
            return existing
        event = EmergencyEvent(
            customer_id=customer.id,
            description=analysis.description,
            maintenance_type=analysis.maintenance_type,
            safety_category=analysis.safety_category,
            building_number=customer.building_number,
            apartment_number=customer.apartment_number,
            fault_location=analysis.fault_location,
            status=EmergencyStatus.ESCALATED,
        )
        db.add(event)
        db.flush()
        residence = ""
        if customer.building_number or customer.apartment_number:
            residence = (
                f" مبنى {customer.building_number or '—'}"
                f" شقة {customer.apartment_number or '—'}."
            )
        notification_service.notify_admins(
            db,
            NotificationType.EMERGENCY_ESCALATED,
            "تصعيد طارئ: حالة سلامة حرجة",
            f"رصد النظام حالة حرجة من العميل {customer.full_name}.{residence} "
            f"الوصف: {analysis.description}",
        )
        event_id = event.id
    return db.get(EmergencyEvent, event_id)


def link_event_to_ticket(
    db: Session, customer_id: int, description: str, ticket_id: int
) -> None:
    """Link a previously escalated event once the customer confirms."""
    event = (
        db.query(EmergencyEvent)
        .filter(
            EmergencyEvent.customer_id == customer_id,
            EmergencyEvent.description == description,
            EmergencyEvent.status == EmergencyStatus.ESCALATED,
        )
        .order_by(EmergencyEvent.id.desc())
        .first()
    )
    if event is not None:
        event.ticket_id = ticket_id
        event.status = EmergencyStatus.LINKED_TO_TICKET


def list_emergencies(db: Session, limit: int = 100) -> list[EmergencyEvent]:
    return (
        db.query(EmergencyEvent)
        .order_by(EmergencyEvent.id.desc())
        .limit(limit)
        .all()
    )
