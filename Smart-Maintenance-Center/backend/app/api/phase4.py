"""Phase 4 API: preventive plans, ticket costs/parts, ML review.

Admin routes live under /admin (same prefix as app.api.admin);
ticket-cost routes under /tickets; upcoming preventive visits under
/preventive for every role (visibility enforced in the service).
"""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.api.auth import get_current_user
from app.core.permissions import (
    get_current_admin,
    get_current_customer,
    require_roles,
)
from app.db.database import get_db
from app.models.user import User, UserRole
from app.schemas.phase4 import (
    CostEntryCreate,
    CostEntryUpdate,
    CostVisibilityUpdate,
    MlReviewRequest,
    PartCreate,
    PartUpdate,
    PostponeRequest,
    PreventiveRescheduleRequest,
    PreventivePlanCreate,
    PreventivePlanUpdate,
    SkipRequest,
)
from app.services import cost_service, ml_review_service, preventive_service
from app.services.errors import ServiceError

admin_router = APIRouter(prefix="/admin", tags=["Phase 4 Admin"])
ticket_router = APIRouter(prefix="/tickets", tags=["Ticket Costs"])
preventive_router = APIRouter(prefix="/preventive", tags=["Preventive"])
customer_router = APIRouter(
    prefix="/customer", tags=["Customer Preventive Visits"]
)
parts_router = APIRouter(prefix="/parts", tags=["Parts"])


def _call(func, *args, **kwargs):
    try:
        return func(*args, **kwargs)
    except ServiceError as error:
        raise HTTPException(
            status_code=error.status_code, detail=error.detail
        )


# ---------------------------------------------------------------------------
# Preventive plans
# ---------------------------------------------------------------------------

@admin_router.get("/preventive-plans")
def list_preventive_plans(
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    """Listing also generates due tickets (opportunistic scheduling)."""
    return preventive_service.list_plans(db, admin_id=admin.id)


@admin_router.post(
    "/preventive-plans", status_code=status.HTTP_201_CREATED
)
def create_preventive_plan(
    data: PreventivePlanCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    plan = _call(
        preventive_service.create_plan, db, admin.id, data.model_dump()
    )
    return preventive_service.plan_to_dict(plan)


@admin_router.patch("/preventive-plans/{plan_id}")
def update_preventive_plan(
    plan_id: int,
    data: PreventivePlanUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    plan = _call(
        preventive_service.update_plan, db, plan_id, admin.id,
        data.model_dump(exclude_unset=True),
    )
    return preventive_service.plan_to_dict(plan)


@admin_router.post("/preventive-plans/{plan_id}/generate")
def generate_preventive_ticket(
    plan_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return _call(preventive_service.generate_now, db, plan_id, admin.id)


@admin_router.post("/preventive-plans/{plan_id}/skip")
def skip_preventive_cycle(
    plan_id: int,
    data: SkipRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    plan = _call(
        preventive_service.skip_cycle, db, plan_id, admin.id, data.reason
    )
    return preventive_service.plan_to_dict(plan)


@admin_router.post("/preventive-plans/{plan_id}/postpone")
def postpone_preventive_cycle(
    plan_id: int,
    data: PostponeRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    plan = _call(
        preventive_service.postpone_cycle, db, plan_id, admin.id,
        data.next_due_at, data.reason,
    )
    return preventive_service.plan_to_dict(plan)


@admin_router.post("/preventive-plans/{plan_id}/pause")
def pause_preventive_plan(
    plan_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    plan = _call(
        preventive_service.set_active, db, plan_id, admin.id, False
    )
    return preventive_service.plan_to_dict(plan)


@admin_router.post("/preventive-plans/{plan_id}/resume")
def resume_preventive_plan(
    plan_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    plan = _call(
        preventive_service.set_active, db, plan_id, admin.id, True
    )
    return preventive_service.plan_to_dict(plan)


@admin_router.delete(
    "/preventive-plans/{plan_id}", status_code=status.HTTP_204_NO_CONTENT
)
def delete_preventive_plan(
    plan_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    _call(preventive_service.delete_plan, db, plan_id, admin.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@admin_router.get("/preventive-plans/{plan_id}/occurrences")
def preventive_occurrences(
    plan_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return _call(preventive_service.list_occurrences, db, plan_id)


@admin_router.post("/preventive/check")
def preventive_check(
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    """Protected due-generation check (external cron may call it)."""
    return {"generated": preventive_service.run_due_check(db, admin.id)}


@preventive_router.get("/upcoming")
def upcoming_preventive(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return preventive_service.upcoming_for_user(db, user)


# Customer's own preventive visits (strict unit/link visibility).
@customer_router.get("/preventive-visits")
def customer_preventive_visits(
    db: Session = Depends(get_db),
    customer: User = Depends(get_current_customer),
):
    return {"visits": preventive_service.customer_visits(db, customer)}


@customer_router.post("/preventive-visits/{plan_id}/confirm")
def confirm_preventive_visit(
    plan_id: int,
    db: Session = Depends(get_db),
    customer: User = Depends(get_current_customer),
):
    return _call(
        preventive_service.confirm_customer_visit, db, customer, plan_id
    )


@customer_router.post("/preventive-visits/{plan_id}/reschedule-request")
def reschedule_preventive_visit(
    plan_id: int,
    data: PreventiveRescheduleRequest,
    db: Session = Depends(get_db),
    customer: User = Depends(get_current_customer),
):
    """Stores the request for admin decision; next_due_at is unchanged."""
    return _call(
        preventive_service.request_customer_visit_reschedule,
        db, customer, plan_id, data.preferred_at, data.note,
    )


@customer_router.get("/preventive-visits/{plan_id}/calendar.ics")
def preventive_visit_calendar(
    plan_id: int,
    db: Session = Depends(get_db),
    customer: User = Depends(get_current_customer),
):
    filename, content = _call(
        preventive_service.customer_visit_ics, db, customer, plan_id
    )
    return Response(
        content=content,
        media_type="text/calendar; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"'
        },
    )


# ---------------------------------------------------------------------------
# Ticket costs
# ---------------------------------------------------------------------------

@ticket_router.get("/{ticket_id}/costs")
def list_ticket_costs(
    ticket_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return _call(cost_service.list_costs, db, user, ticket_id)


@ticket_router.post(
    "/{ticket_id}/costs", status_code=status.HTTP_201_CREATED
)
def add_ticket_cost(
    ticket_id: int,
    data: CostEntryCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    entry = _call(
        cost_service.add_cost, db, user, ticket_id, data.model_dump()
    )
    return cost_service.entry_to_dict(entry)


@ticket_router.patch("/{ticket_id}/costs/{entry_id}")
def update_ticket_cost(
    ticket_id: int,
    entry_id: int,
    data: CostEntryUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    entry = _call(
        cost_service.update_cost, db, user, ticket_id, entry_id,
        data.model_dump(exclude_unset=True),
    )
    return cost_service.entry_to_dict(entry)


@ticket_router.delete(
    "/{ticket_id}/costs/{entry_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_ticket_cost(
    ticket_id: int,
    entry_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    _call(cost_service.delete_cost, db, user, ticket_id, entry_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@ticket_router.post("/{ticket_id}/costs/{entry_id}/approve")
def approve_ticket_cost(
    ticket_id: int,
    entry_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    entry = _call(
        cost_service.approve_cost, db, admin, ticket_id, entry_id
    )
    return cost_service.entry_to_dict(entry)


@admin_router.patch("/tickets/{ticket_id}/cost-visibility")
def set_cost_visibility(
    ticket_id: int,
    data: CostVisibilityUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    ticket = _call(
        cost_service.set_cost_visibility, db, admin, ticket_id,
        data.visible,
    )
    return {
        "ticket_id": ticket.id,
        "cost_visible_to_customer": bool(ticket.cost_visible_to_customer),
    }


# ---------------------------------------------------------------------------
# Parts catalog + cost report
# ---------------------------------------------------------------------------

@parts_router.get("")
def list_parts(
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles(UserRole.ADMIN, UserRole.TECHNICIAN)
    ),
):
    return cost_service.list_parts(db)


@admin_router.get("/parts")
def admin_list_parts(
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return cost_service.list_parts(db, include_inactive=True)


@admin_router.post("/parts", status_code=status.HTTP_201_CREATED)
def create_part(
    data: PartCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return _call(cost_service.create_part, db, admin, data.model_dump())


@admin_router.patch("/parts/{part_id}")
def update_part(
    part_id: int,
    data: PartUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return _call(
        cost_service.update_part, db, admin, part_id,
        data.model_dump(exclude_unset=True),
    )


@admin_router.delete(
    "/parts/{part_id}", status_code=status.HTTP_204_NO_CONTENT
)
def delete_part(
    part_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    _call(cost_service.delete_part, db, admin, part_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@admin_router.get("/reports/costs")
def cost_report(
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return cost_service.cost_report(db, date_from, date_to)


@admin_router.get("/reports/costs.csv")
def cost_report_csv(
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    report = cost_service.cost_report(db, date_from, date_to)
    return Response(
        content=cost_service.cost_report_csv(report),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition":
                'attachment; filename="cost-report.csv"'
        },
    )


# ---------------------------------------------------------------------------
# ML review
# ---------------------------------------------------------------------------

@admin_router.get("/ml-review/queue")
def ml_review_queue(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return ml_review_service.review_queue(db, limit=limit, offset=offset)


@admin_router.get("/ml-review/metrics")
def ml_review_metrics(
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return ml_review_service.metrics(db)


@admin_router.get("/ml-review/export")
def ml_review_export(
    format: str = Query(default="jsonl", pattern="^(jsonl|csv)$"),
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    content, media_type, filename = ml_review_service.export_reviewed(
        db, admin, fmt=format
    )
    return Response(
        content=content,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"'
        },
    )


@admin_router.post("/ml-review/{ticket_id}")
def ml_review_ticket(
    ticket_id: int,
    data: MlReviewRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return _call(
        ml_review_service.review_ticket, db, admin, ticket_id,
        data.choice, data.category, data.note,
    )
