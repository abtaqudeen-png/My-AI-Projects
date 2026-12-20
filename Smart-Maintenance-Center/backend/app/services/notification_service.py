"""Persisted in-app notifications.

Creation helpers only ``add`` rows; the caller owns the transaction so a
notification is committed atomically with the change it describes.
"""

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.notification import Notification, NotificationType
from app.models.user import User, UserRole
from app.services.errors import ServiceError


def notify(
    db: Session,
    user_id: int,
    type: NotificationType,
    title: str,
    message: str,
    ticket_id: int | None = None,
) -> Notification:
    notification = Notification(
        user_id=user_id,
        ticket_id=ticket_id,
        type=type,
        title=title,
        message=message,
        is_read=False,
    )
    db.add(notification)
    return notification


def notify_admins(
    db: Session,
    type: NotificationType,
    title: str,
    message: str,
    ticket_id: int | None = None,
    exclude_user_id: int | None = None,
) -> list[Notification]:
    """Notify every active admin (important events), optionally skipping the actor."""
    admins = (
        db.query(User)
        .filter(User.role == UserRole.ADMIN, User.is_active.is_(True))
        .all()
    )
    created = []
    for admin in admins:
        if exclude_user_id is not None and admin.id == exclude_user_id:
            continue
        created.append(notify(db, admin.id, type, title, message, ticket_id))
    return created


def list_notifications(
    db: Session,
    user_id: int,
    unread_only: bool = False,
    limit: int = 50,
    offset: int = 0,
) -> list[Notification]:
    query = db.query(Notification).filter(Notification.user_id == user_id)
    if unread_only:
        query = query.filter(Notification.is_read.is_(False))
    return (
        query.order_by(Notification.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )


def unread_count(db: Session, user_id: int) -> int:
    return (
        db.query(Notification)
        .filter(
            Notification.user_id == user_id,
            Notification.is_read.is_(False),
        )
        .count()
    )


def mark_as_read(db: Session, user_id: int, notification_id: int) -> Notification:
    notification = (
        db.query(Notification)
        .filter(
            Notification.id == notification_id,
            Notification.user_id == user_id,
        )
        .first()
    )
    if notification is None:
        raise ServiceError(404, "الإشعار غير موجود")
    if not notification.is_read:
        notification.is_read = True
        notification.read_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(notification)
    return notification


def mark_all_as_read(db: Session, user_id: int) -> int:
    now = datetime.now(timezone.utc)
    updated = (
        db.query(Notification)
        .filter(
            Notification.user_id == user_id,
            Notification.is_read.is_(False),
        )
        .update(
            {Notification.is_read: True, Notification.read_at: now},
            synchronize_session=False,
        )
    )
    db.commit()
    db.expire_all()
    return updated
