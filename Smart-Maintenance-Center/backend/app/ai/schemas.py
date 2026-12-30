"""Contract for the reserved customer AI chat (see ``app/ai/__init__.py``)."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _strip(value):
    return value.strip() if isinstance(value, str) else value


class AiStatusResponse(BaseModel):
    enabled: bool
    feature: str
    message: str


class AiChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    # Optional: continue an existing conversation / link a ticket.
    conversation_id: int | None = None
    ticket_id: int | None = None

    _strip_message = field_validator("message", mode="before")(_strip)


class AiTicketDraftResponse(BaseModel):
    """Extracted draft handed to the UI so it can offer one-tap
    ticket creation from the draft. Carries no type/severity/
    priority: the rules decide those in the summary-and-confirm
    flow the customer still goes through."""

    description: str
    fault_location: str | None = None
    started_since: str | None = None
    ready_for_review: bool = False


class AiChatResponse(BaseModel):
    conversation_id: int
    reply: str
    # Present only when the model extracted a usable description.
    # Always None for critical-safety escalation replies.
    draft: AiTicketDraftResponse | None = None


class HandoffRequest(BaseModel):
    """طلب تحدث مع موظف: optional message and own-ticket link."""

    message: str | None = Field(default=None, max_length=2000)
    ticket_id: int | None = None

    model_config = ConfigDict(extra="forbid")

    _strip_message = field_validator("message", mode="before")(_strip)


class HandoffResponse(BaseModel):
    id: int
    message: str
    ticket_id: int | None = None
    created_at: datetime | None = None
    deduplicated: bool = False
