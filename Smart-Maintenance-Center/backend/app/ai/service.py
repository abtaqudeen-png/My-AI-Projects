"""AI assistant service seam.

The default implementation is deliberately disabled: it never invents a
reply and never calls a provider. The AI phase replaces
``get_ai_service()`` with a real provider implementation of the same
protocol; the router and the frontend contract do not change.
"""

from typing import Protocol

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.user import User
from app.services.errors import ServiceError

FEATURE = "customer_chat"
DISABLED_MESSAGE = (
    "المحادثة الحرة بنموذج لغوي (LLM) غير مفعّلة في هذه المرحلة. "
    "المحادثة الموجهة تعمل بقواعد النظام، ويقترح نموذج ML تجريبي "
    "تصنيف البلاغ ودرجة ثقته في ملخص المراجعة، وقواعد النظام تحسم "
    "النوع والخطورة والأولوية."
)


class AiAssistantService(Protocol):
    """What a future AI provider must implement."""

    @property
    def enabled(self) -> bool: ...

    def reply(
        self,
        db: Session,
        customer: User,
        message: str,
        conversation_id: int | None = None,
        ticket_id: int | None = None,
    ) -> dict:
        """Persist the exchange (scoped by ``customer.id``) and return
        ``{"conversation_id": int, "reply": str}``."""
        ...


class DisabledAiAssistant:
    """Honest placeholder: reports disabled, refuses to fake a reply."""

    @property
    def enabled(self) -> bool:
        # No provider is implemented yet, so the assistant stays disabled
        # even if AI_ENABLED is set prematurely in the environment.
        return False

    def reply(self, db, customer, message, conversation_id=None, ticket_id=None):
        raise ServiceError(501, DISABLED_MESSAGE)


def get_ai_service() -> AiAssistantService:
    # AI phase: if settings.AI_ENABLED and settings.AI_PROVIDER, return the
    # provider implementation here (key from environment only).
    _ = (settings.AI_ENABLED, settings.AI_PROVIDER)
    return DisabledAiAssistant()
