"""Reserved AI routes.

- ``GET  /api/ai/status`` -- any signed-in user; tells the UI honestly
  whether the assistant is enabled (currently always ``false``).
- ``POST /api/ai/chat``   -- customers only; currently answers 501 with
  an Arabic "not enabled yet" message instead of a fake reply. The
  request/response contract is final, so enabling a provider later
  needs no frontend change.
- ``POST /api/ai/handoff`` -- customers only; طلب تحدث مع موظف: a real
  escalation record + admin notifications (not a live chat).
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.ai.schemas import (
    AiChatRequest,
    AiChatResponse,
    AiStatusResponse,
    HandoffRequest,
    HandoffResponse,
)
from app.ai.service import DISABLED_MESSAGE, FEATURE, get_ai_service
from app.api.auth import get_current_user
from app.core.permissions import get_current_customer
from app.db.database import get_db
from app.models.user import User
from app.services.errors import ServiceError

router = APIRouter(prefix="/ai", tags=["AI Assistant (reserved)"])


@router.get("/status", response_model=AiStatusResponse)
def ai_status(current_user: User = Depends(get_current_user)):
    service = get_ai_service()
    return AiStatusResponse(
        enabled=service.enabled,
        feature=FEATURE,
        message=(
            "المساعد الذكي مفعّل."
            if service.enabled
            else DISABLED_MESSAGE
        ),
    )


@router.post("/chat", response_model=AiChatResponse)
def ai_chat(
    data: AiChatRequest,
    db: Session = Depends(get_db),
    customer: User = Depends(get_current_customer),
):
    try:
        return get_ai_service().reply(
            db,
            customer,
            data.message,
            conversation_id=data.conversation_id,
            ticket_id=data.ticket_id,
        )
    except ServiceError as error:
        raise HTTPException(
            status_code=error.status_code, detail=error.detail
        )


@router.post("/handoff", response_model=HandoffResponse)
def ai_handoff(
    data: HandoffRequest,
    db: Session = Depends(get_db),
    customer: User = Depends(get_current_customer),
):
    from app.services import human_handoff_service

    try:
        return human_handoff_service.request_handoff(
            db, customer, data.message, data.ticket_id
        )
    except ServiceError as error:
        raise HTTPException(
            status_code=error.status_code, detail=error.detail
        )
