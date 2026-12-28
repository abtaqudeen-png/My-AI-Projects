"""Attachment byte storage abstraction.

The only implemented backend today is ``database``: bytes live in the
``ticket_attachments.data`` blob. That keeps the ephemeral Vercel demo
working with no extra (paid/external) service, at the honest cost
that demo attachments are lost on cold restart together with the
rest of the demo database.

A future external object-storage backend (selected purely by the
``ATTACHMENT_STORAGE`` environment variable) would implement the same
three operations, keep ``data`` null and fill ``storage_key``; the
API, permissions and UI would not change, and bytes would still only
be served through the authenticated download endpoint -- never via a
public URL.
"""

from app.core.config import settings
from app.models.ticket_attachment import TicketAttachment
from app.services.errors import ServiceError


class DatabaseAttachmentStorage:
    name = "database"

    def put(self, attachment: TicketAttachment, data: bytes) -> None:
        attachment.storage_backend = self.name
        attachment.storage_key = None
        attachment.data = data

    def get(self, attachment: TicketAttachment) -> bytes:
        if attachment.data is None:
            raise ServiceError(404, "المرفق غير موجود")
        return bytes(attachment.data)

    def delete(self, attachment: TicketAttachment) -> None:
        attachment.data = None


def get_storage() -> DatabaseAttachmentStorage:
    if settings.ATTACHMENT_STORAGE != DatabaseAttachmentStorage.name:
        # Fail honestly instead of silently writing somewhere else.
        raise ServiceError(
            503,
            "تخزين المرفقات الخارجي غير مفعّل بعد في هذا النشر؛ "
            "التخزين الحالي داخل قاعدة البيانات فقط",
        )
    return DatabaseAttachmentStorage()
