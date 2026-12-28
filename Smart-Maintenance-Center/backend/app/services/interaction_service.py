"""Phase 2 ticket interactions: comments, attachments, rating.

Visibility is identical to ticket visibility (enforced in the
backend, never by hiding UI): the customer owner, the *currently*
assigned technician and admins. A former technician (reassigned,
rejected, withdrawn, or replaced after a reopen) loses access to the
thread, the attachments and the ratings exactly as they lose the
ticket itself; invisible tickets are 404 so existence is not leaked.

Internal notes are a stricter subset: admin/technician only. The
customer never receives them in the comment list, the ticket
history (internal entries are filtered out), or notifications, and
notification texts never quote comment bodies, so nothing persists
in a former technician's notification list after reassignment.

Comments are append-only: no edit and no delete, by design.
"""

import re
import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.models.notification import NotificationType
from app.models.ticket import Ticket, TicketStatus
from app.models.ticket_attachment import AttachmentCategory, TicketAttachment
from app.models.ticket_comment import CommentVisibility, TicketComment
from app.models.ticket_history import TicketEventType
from app.models.ticket_rating import TicketRating
from app.models.user import User, UserRole
from app.services import notification_service
from app.services.attachment_storage import get_storage
from app.services.audit_service import record_audit
from app.services.errors import ServiceError
from app.services.history_service import record_history
from app.services.ticket_service import get_visible_ticket
from app.services.transactions import write_transaction

ROLE_LABELS = {
    UserRole.ADMIN: "مدير",
    UserRole.TECHNICIAN: "فني",
    UserRole.CUSTOMER: "عميل",
}

CATEGORY_LABELS = {
    AttachmentCategory.BEFORE: "قبل الإصلاح",
    AttachmentCategory.AFTER: "بعد الإصلاح",
    AttachmentCategory.OTHER: "أخرى",
}


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _notify_other_parties(
    db: Session,
    ticket: Ticket,
    actor: User,
    *,
    type: NotificationType,
    title: str,
    message: str,
    include_customer: bool = True,
) -> None:
    """Notify the ticket's other parties, respecting visibility.

    ``include_customer=False`` is for internal notes: admins and the
    current technician only, never the customer.
    """
    recipients: set[int] = set()
    if include_customer and ticket.customer_id != actor.id:
        recipients.add(ticket.customer_id)
    if ticket.technician_id is not None and ticket.technician_id != actor.id:
        recipients.add(ticket.technician_id)
    for user_id in sorted(recipients):
        notification_service.notify(
            db, user_id, type, title, message, ticket_id=ticket.id
        )
    notification_service.notify_admins(
        db, type, title, message,
        ticket_id=ticket.id, exclude_user_id=actor.id,
    )


# ---------------------------------------------------------------------------
# Comments
# ---------------------------------------------------------------------------

def list_comments(
    db: Session, user: User, ticket_id: int
) -> list[TicketComment]:
    get_visible_ticket(db, user, ticket_id)
    query = (
        db.query(TicketComment)
        .options(joinedload(TicketComment.author))
        .filter(TicketComment.ticket_id == ticket_id)
    )
    if user.role == UserRole.CUSTOMER:
        # Internal notes never reach the customer, in any form.
        query = query.filter(
            TicketComment.visibility == CommentVisibility.SHARED
        )
    return query.order_by(TicketComment.id.asc()).all()


def add_comment(
    db: Session,
    user: User,
    ticket_id: int,
    body: str,
    visibility: CommentVisibility,
) -> TicketComment:
    body = (body or "").strip()
    if not body:
        raise ServiceError(422, "اكتب نص التعليق أولًا")
    if visibility == CommentVisibility.INTERNAL and (
        user.role == UserRole.CUSTOMER
    ):
        raise ServiceError(
            403, "الملاحظات الداخلية متاحة للإدارة والفني فقط"
        )
    with write_transaction(db):
        actor = db.get(User, user.id)
        ticket = get_visible_ticket(db, actor, ticket_id)
        if ticket.status == TicketStatus.CANCELLED:
            # Shared thread closes on cancellation; only an admin
            # internal note may still be recorded.
            if not (
                actor.role == UserRole.ADMIN
                and visibility == CommentVisibility.INTERNAL
            ):
                raise ServiceError(
                    409,
                    "البلاغ ملغى؛ التعليقات المشتركة مغلقة، "
                    "ويمكن للإدارة فقط إضافة ملاحظة داخلية",
                )
        comment = TicketComment(
            ticket_id=ticket.id,
            author_id=actor.id,
            visibility=visibility,
            body=body,
        )
        db.add(comment)
        db.flush()
        internal = visibility == CommentVisibility.INTERNAL
        record_history(
            db, ticket, TicketEventType.COMMENT_ADDED,
            actor_id=actor.id,
            details=(
                f"أضاف {actor.full_name} ({ROLE_LABELS[actor.role]}) "
                + ("ملاحظة داخلية" if internal else "تعليقًا")
            ),
            is_internal=internal,
        )
        record_audit(
            db, actor_id=actor.id,
            action=(
                "ticket.internal_note_added" if internal
                else "ticket.comment_added"
            ),
            entity_type="ticket_comment", entity_id=comment.id,
            after={
                "ticket_id": ticket.id,
                "visibility": visibility.value,
            },
        )
        _notify_other_parties(
            db, ticket, actor,
            type=NotificationType.TICKET_COMMENT,
            title=(
                "ملاحظة داخلية جديدة على بلاغ" if internal
                else "تعليق جديد على بلاغ"
            ),
            # No body excerpt: notifications outlive reassignment.
            message=(
                f"أضاف {actor.full_name} ({ROLE_LABELS[actor.role]}) "
                + ("ملاحظة داخلية" if internal else "تعليقًا")
                + f" على البلاغ رقم {ticket.id} «{ticket.title}»."
            ),
            include_customer=not internal,
        )
        comment_id = comment.id
    return (
        db.query(TicketComment)
        .options(joinedload(TicketComment.author))
        .filter(TicketComment.id == comment_id)
        .one()
    )


# ---------------------------------------------------------------------------
# Attachments
# ---------------------------------------------------------------------------

# Magic-byte signatures -> (content type, extension). The client's
# declared type/extension are never trusted.
_SIGNATURES = [
    (b"\xff\xd8\xff", "image/jpeg", "jpg"),
    (b"\x89PNG\r\n\x1a\n", "image/png", "png"),
    (b"GIF87a", "image/gif", "gif"),
    (b"GIF89a", "image/gif", "gif"),
    (b"%PDF-", "application/pdf", "pdf"),
]


def detect_file_type(data: bytes) -> tuple[str, str] | None:
    for signature, content_type, extension in _SIGNATURES:
        if data.startswith(signature):
            return content_type, extension
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp", "webp"
    return None


def sanitize_filename(name: str | None, extension: str) -> str:
    """Display name only; never used as a filesystem path."""
    raw = (name or "").replace("\\", "/").split("/")[-1]
    raw = re.sub(r"[\x00-\x1f\x7f]", "", raw).strip().strip(".")
    if not raw:
        return f"مرفق.{extension}"
    return raw[:200]


def list_attachments(
    db: Session, user: User, ticket_id: int
) -> list[TicketAttachment]:
    get_visible_ticket(db, user, ticket_id)
    return (
        db.query(TicketAttachment)
        .options(joinedload(TicketAttachment.uploader))
        .filter(TicketAttachment.ticket_id == ticket_id)
        .order_by(TicketAttachment.id.asc())
        .all()
    )


def add_attachment(
    db: Session,
    user: User,
    ticket_id: int,
    *,
    category: AttachmentCategory,
    filename: str | None,
    data: bytes,
) -> TicketAttachment:
    if not data:
        raise ServiceError(422, "الملف فارغ؛ اختر صورة أو ملف PDF صالحًا")
    if len(data) > settings.ATTACHMENT_MAX_BYTES:
        raise ServiceError(
            413,
            "حجم الملف يتجاوز الحد المسموح "
            f"({settings.ATTACHMENT_MAX_BYTES // (1024 * 1024)} ميغابايت)",
        )
    detected = detect_file_type(data)
    if detected is None:
        raise ServiceError(
            422,
            "نوع الملف غير مدعوم؛ المرفقات صور (JPG/PNG/GIF/WebP) "
            "أو PDF فقط، ويُتحقق من محتوى الملف فعليًا",
        )
    content_type, extension = detected
    storage = get_storage()
    with write_transaction(db):
        actor = db.get(User, user.id)
        ticket = get_visible_ticket(db, actor, ticket_id)
        if (
            ticket.status == TicketStatus.CANCELLED
            and actor.role != UserRole.ADMIN
        ):
            raise ServiceError(
                409,
                "البلاغ ملغى؛ رفع المرفقات مغلق، "
                "ويمكن للإدارة فقط إضافة مرفق",
            )
        count = (
            db.query(TicketAttachment)
            .filter(TicketAttachment.ticket_id == ticket.id)
            .count()
        )
        if count >= settings.ATTACHMENT_MAX_PER_TICKET:
            raise ServiceError(
                409,
                "وصل البلاغ إلى الحد الأقصى للمرفقات "
                f"({settings.ATTACHMENT_MAX_PER_TICKET} مرفقًا)؛ "
                "احذف مرفقًا قبل إضافة آخر",
            )
        attachment = TicketAttachment(
            ticket_id=ticket.id,
            uploader_id=actor.id,
            category=category,
            original_filename=sanitize_filename(filename, extension),
            stored_filename=f"{uuid.uuid4().hex}.{extension}",
            content_type=content_type,
            size_bytes=len(data),
        )
        storage.put(attachment, data)
        db.add(attachment)
        db.flush()
        record_history(
            db, ticket, TicketEventType.ATTACHMENT_ADDED,
            actor_id=actor.id,
            details=(
                f"رفع {actor.full_name} ({ROLE_LABELS[actor.role]}) "
                f"مرفقًا ({CATEGORY_LABELS[category]}): "
                f"{attachment.original_filename}"
            ),
        )
        record_audit(
            db, actor_id=actor.id, action="ticket.attachment_added",
            entity_type="ticket_attachment", entity_id=attachment.id,
            after={
                "ticket_id": ticket.id,
                "category": category.value,
                "content_type": content_type,
                "size_bytes": len(data),
            },
        )
        _notify_other_parties(
            db, ticket, actor,
            type=NotificationType.TICKET_ATTACHMENT,
            title="مرفق جديد على بلاغ",
            message=(
                f"رفع {actor.full_name} ({ROLE_LABELS[actor.role]}) "
                f"مرفقًا ({CATEGORY_LABELS[category]}) على البلاغ "
                f"رقم {ticket.id} «{ticket.title}»."
            ),
        )
        attachment_id = attachment.id
    return (
        db.query(TicketAttachment)
        .options(joinedload(TicketAttachment.uploader))
        .filter(TicketAttachment.id == attachment_id)
        .one()
    )


def _get_visible_attachment(
    db: Session, user: User, ticket_id: int, attachment_id: int
) -> tuple[Ticket, TicketAttachment]:
    ticket = get_visible_ticket(db, user, ticket_id)
    attachment = (
        db.query(TicketAttachment)
        .options(joinedload(TicketAttachment.uploader))
        .filter(
            TicketAttachment.id == attachment_id,
            TicketAttachment.ticket_id == ticket_id,
        )
        .first()
    )
    if attachment is None:
        raise ServiceError(404, "المرفق غير موجود")
    return ticket, attachment


def download_attachment(
    db: Session, user: User, ticket_id: int, attachment_id: int
) -> tuple[TicketAttachment, bytes]:
    """Authenticated download/view only; no public URLs exist."""
    _, attachment = _get_visible_attachment(
        db, user, ticket_id, attachment_id
    )
    return attachment, get_storage().get(attachment)


def delete_attachment(
    db: Session, user: User, ticket_id: int, attachment_id: int
) -> None:
    """Only the uploader or an admin may delete, with audit."""
    with write_transaction(db):
        actor = db.get(User, user.id)
        ticket, attachment = _get_visible_attachment(
            db, actor, ticket_id, attachment_id
        )
        if actor.role != UserRole.ADMIN and (
            attachment.uploader_id != actor.id
        ):
            raise ServiceError(
                403, "حذف المرفق متاح لمن رفعه أو للإدارة فقط"
            )
        snapshot = {
            "ticket_id": ticket.id,
            "category": attachment.category.value,
            "original_filename": attachment.original_filename,
            "uploader_id": attachment.uploader_id,
        }
        get_storage().delete(attachment)
        db.delete(attachment)
        db.flush()
        record_history(
            db, ticket, TicketEventType.ATTACHMENT_DELETED,
            actor_id=actor.id,
            details=(
                f"حذف {actor.full_name} ({ROLE_LABELS[actor.role]}) "
                f"مرفقًا ({CATEGORY_LABELS[AttachmentCategory(snapshot['category'])]})"
                f": {snapshot['original_filename']}"
            ),
        )
        record_audit(
            db, actor_id=actor.id, action="ticket.attachment_deleted",
            entity_type="ticket_attachment", entity_id=attachment_id,
            before=snapshot,
        )


# ---------------------------------------------------------------------------
# Customer rating
# ---------------------------------------------------------------------------

def list_ratings(
    db: Session, user: User, ticket_id: int
) -> list[TicketRating]:
    get_visible_ticket(db, user, ticket_id)
    return (
        db.query(TicketRating)
        .options(joinedload(TicketRating.technician))
        .filter(TicketRating.ticket_id == ticket_id)
        .order_by(TicketRating.completion_number.asc())
        .all()
    )


def rate_ticket(
    db: Session,
    user: User,
    ticket_id: int,
    stars: int,
    comment: str | None,
) -> TicketRating:
    """Rate (or edit the rating of) the current completion.

    Customer owner only, completed tickets only. Editable until the
    ticket is reopened; after a reopen the old rating is preserved
    as pre-reopen and the next completion gets a fresh rating row.
    Never changes severity/priority/SLA retroactively.
    """
    if user.role != UserRole.CUSTOMER:
        raise ServiceError(403, "تقييم الخدمة متاح للعميل صاحب البلاغ فقط")
    comment = (comment or "").strip() or None
    with write_transaction(db):
        actor = db.get(User, user.id)
        ticket = get_visible_ticket(db, actor, ticket_id)
        if ticket.status != TicketStatus.COMPLETED:
            raise ServiceError(
                409, "التقييم متاح بعد اكتمال البلاغ فقط"
            )
        completion_number = max(ticket.completion_count or 0, 1)
        rating = (
            db.query(TicketRating)
            .filter(
                TicketRating.ticket_id == ticket.id,
                TicketRating.completion_number == completion_number,
            )
            .first()
        )
        edited = rating is not None
        previous_stars = rating.stars if rating else None
        if rating is None:
            rating = TicketRating(
                ticket_id=ticket.id,
                customer_id=actor.id,
                technician_id=ticket.technician_id,
                completion_number=completion_number,
                stars=stars,
                comment=comment,
            )
            db.add(rating)
        else:
            rating.stars = stars
            rating.comment = comment
            rating.updated_at = _now()
        db.flush()
        record_history(
            db, ticket, TicketEventType.RATED,
            actor_id=actor.id,
            details=(
                f"{'عدّل' if edited else 'قيّم'} العميل الخدمة: "
                f"{stars} من 5"
            ),
        )
        record_audit(
            db, actor_id=actor.id,
            action="ticket.rating_updated" if edited else "ticket.rated",
            entity_type="ticket_rating", entity_id=rating.id,
            before={"stars": previous_stars} if edited else None,
            after={
                "ticket_id": ticket.id,
                "stars": stars,
                "completion_number": completion_number,
            },
        )
        if ticket.technician_id is not None:
            notification_service.notify(
                db, ticket.technician_id,
                NotificationType.TICKET_RATED,
                "قيّم العميل خدمتك" if not edited else "عدّل العميل تقييمه",
                f"قيّم العميل البلاغ رقم {ticket.id} «{ticket.title}» "
                f"بـ{stars} من 5.",
                ticket_id=ticket.id,
            )
        notification_service.notify_admins(
            db, NotificationType.TICKET_RATED,
            "تقييم عميل جديد" if not edited else "تعديل تقييم عميل",
            f"قيّم العميل {actor.full_name} البلاغ رقم {ticket.id} "
            f"«{ticket.title}» بـ{stars} من 5.",
            ticket_id=ticket.id,
        )
        rating_id = rating.id
    return (
        db.query(TicketRating)
        .options(joinedload(TicketRating.technician))
        .filter(TicketRating.id == rating_id)
        .one()
    )
