from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.api.serializers import assignment_response, ticket_response
from app.core.permissions import get_current_admin, get_current_technician
from app.db.database import get_db
from app.models.ticket import TicketPriority, TicketSeverity, TicketStatus
from app.models.ticket_assignment import AssignmentStatus
from app.models.user import User, UserRole
from app.schemas.admin import (
    AdminAlertsResponse,
    AdminCustomerCreate,
    AdminStatsResponse,
    AdminTechnicianCreate,
    AdminUserCreate,
    AuditLogResponse,
    AvailabilityUpdate,
    ManualAssignRequest,
    TechnicianProfileUpdate,
    BulkAssignRequest,
    BulkPriorityRequest,
    BulkResult,
    ClassificationUpdate,
    PasswordReset,
    UserStatusUpdate,
)
from app.schemas.ticket import AssignmentResponse
from app.schemas.user import UserResponse
from app.services import (
    admin_ticket_service,
    audit_service,
    emergency_service,
    operations_service,
    sla_service,
    ticket_service,
)
from app.services.errors import ServiceError
from app.services.admin_service import (
    create_managed_user,
    get_admin_stats,
    get_user_by_id,
    get_users,
    list_assignments,
    reset_user_password,
    set_availability,
    update_technician_profile,
    update_user_status,
)

router = APIRouter(prefix="/admin", tags=["Admin Management"])


def _create_user(db: Session, data, role: UserRole, admin: User):
    try:
        user = create_managed_user(
            db=db,
            username=data.username,
            full_name=data.full_name,
            password=data.password,
            role=role,
            building_number=getattr(data, "building_number", None),
            apartment_number=getattr(data, "apartment_number", None),
            actor_id=admin.id,
            profile=(
                data.profile.model_dump()
                if getattr(data, "profile", None) is not None
                else None
            ),
        )
    except ServiceError as error:
        raise HTTPException(status_code=error.status_code, detail=error.detail)
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error))

    if role == UserRole.TECHNICIAN:
        # A new technician may unblock tickets waiting for assignment.
        ticket_service.assign_waiting_tickets(db, actor_id=admin.id)
        db.refresh(user)
    return user


@router.post(
    "/users/customers",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_customer(
    data: AdminCustomerCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return _create_user(db, data, UserRole.CUSTOMER, admin)


@router.post(
    "/users/technicians",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_technician(
    data: AdminTechnicianCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return _create_user(db, data, UserRole.TECHNICIAN, admin)


@router.post(
    "/users/admins",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_admin(
    data: AdminUserCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return _create_user(db, data, UserRole.ADMIN, admin)


@router.get("/users", response_model=list[UserResponse])
def list_users(
    role: UserRole | None = None,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return get_users(db=db, role=role)


@router.get("/users/{user_id}", response_model=UserResponse)
def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    user = get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="المستخدم غير موجود")
    return user


@router.patch("/users/{user_id}/status", response_model=UserResponse)
def change_user_status(
    user_id: int,
    data: UserStatusUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    user = get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="المستخدم غير موجود")

    if user.id == admin.id and not data.is_active:
        raise HTTPException(
            status_code=400,
            detail="لا يمكنك تعطيل حسابك الخاص",
        )

    was_active = user.is_active
    role = user.role
    try:
        user = update_user_status(db=db, user=user, is_active=data.is_active,
                                  actor_id=admin.id)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if role == UserRole.TECHNICIAN and was_active and not data.is_active:
        # Do not leave open tickets stuck with a deactivated technician.
        ticket_service.reassign_open_tickets_of_technician(
            db, user_id, reason="تم تعطيل حساب الفني من الإدارة"
        )
        db.refresh(user)
    elif role == UserRole.TECHNICIAN and not was_active and data.is_active:
        ticket_service.assign_waiting_tickets(db, actor_id=admin.id)
        db.refresh(user)
    return user


@router.patch("/users/{user_id}/password", response_model=UserResponse)
def change_user_password(
    user_id: int,
    data: PasswordReset,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    user = get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="المستخدم غير موجود")
    return reset_user_password(db=db, user=user,
                               new_password=data.new_password,
                               actor_id=admin.id)


@router.get("/stats", response_model=AdminStatsResponse)
def admin_stats(
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    # No scheduler on serverless: check SLA escalation opportunistically.
    sla_service.run_escalation_check(db)
    return get_admin_stats(db)


@router.get("/assignments", response_model=list[AssignmentResponse])
def admin_assignments(
    status_filter: AssignmentStatus | None = Query(default=None, alias="status"),
    technician_id: int | None = None,
    ticket_id: int | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    assignments = list_assignments(
        db,
        status=status_filter,
        technician_id=technician_id,
        ticket_id=ticket_id,
        limit=limit,
        offset=offset,
    )
    return [assignment_response(item) for item in assignments]


@router.get("/emergencies")
def list_emergencies(
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    """Critical safety cases escalated immediately on detection."""
    return [
        {
            "id": event.id,
            "customer_id": event.customer_id,
            "customer_name": event.customer.full_name if event.customer else None,
            "ticket_id": event.ticket_id,
            "description": event.description,
            "maintenance_type": event.maintenance_type,
            "safety_category": event.safety_category,
            "building_number": event.building_number,
            "apartment_number": event.apartment_number,
            "fault_location": event.fault_location,
            "status": event.status.value,
            "created_at": event.created_at,
        }
        for event in emergency_service.list_emergencies(db)
    ]


def _service_call(func, *args, **kwargs):
    try:
        return func(*args, **kwargs)
    except ServiceError as error:
        raise HTTPException(status_code=error.status_code, detail=error.detail)


@router.get("/alerts", response_model=AdminAlertsResponse)
def admin_alerts(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    """Critical/overdue queue; also runs the SLA escalation check."""
    result = admin_ticket_service.admin_alerts(db, limit=limit)
    result["queue"] = [ticket_response(t) for t in result["queue"]]
    return result


@router.post("/sla/check")
def sla_check(
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    """Protected escalation check (callable by an external cron)."""
    return {"escalated": sla_service.run_escalation_check(db)}


@router.patch("/tickets/{ticket_id}/classification")
def update_ticket_classification(
    ticket_id: int,
    data: ClassificationUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    ticket = _service_call(
        admin_ticket_service.admin_update_classification,
        db, ticket_id, admin.id,
        maintenance_type=data.maintenance_type,
        severity=data.severity, priority=data.priority,
        reason=data.reason,
    )
    return ticket_response(ticket)


@router.post("/tickets/bulk-assign", response_model=BulkResult)
def bulk_assign_tickets(
    data: BulkAssignRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return admin_ticket_service.bulk_assign(db, data.ticket_ids, admin.id)


@router.post("/tickets/bulk-priority", response_model=BulkResult)
def bulk_priority_tickets(
    data: BulkPriorityRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return admin_ticket_service.bulk_priority(
        db, data.ticket_ids, admin.id,
        priority=data.priority, reason=data.reason,
    )


@router.get("/tickets/export.csv")
def export_tickets_csv(
    status_filter: TicketStatus | None = Query(default=None, alias="status"),
    severity: TicketSeverity | None = None,
    priority: TicketPriority | None = None,
    maintenance_type: str | None = None,
    technician_id: int | None = None,
    building_number: str | None = None,
    apartment_number: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    critical_only: bool = False,
    overdue_only: bool = False,
    search: str | None = None,
    sort: str = Query(default="newest", pattern="^(newest|urgency)$"),
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    """Filtered export as Excel-compatible CSV (UTF-8 BOM)."""
    tickets = ticket_service.list_tickets(
        db, admin, status=status_filter, limit=1000, offset=0,
        severity=severity, priority=priority,
        maintenance_type=maintenance_type, technician_id=technician_id,
        building_number=building_number,
        apartment_number=apartment_number, date_from=date_from,
        date_to=date_to, critical_only=critical_only,
        overdue_only=overdue_only, search=search, sort=sort,
    )
    return Response(
        content=admin_ticket_service.tickets_to_csv(tickets),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition":
                'attachment; filename="tickets-export.csv"'
        },
    )


@router.get("/audit-log", response_model=list[AuditLogResponse])
def audit_log(
    actor_id: int | None = None,
    action: str | None = None,
    entity_type: str | None = None,
    entity_id: int | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    entries = audit_service.list_audit_logs(
        db, actor_id=actor_id, action=action, entity_type=entity_type,
        entity_id=entity_id, date_from=date_from, date_to=date_to,
        limit=limit, offset=offset,
    )
    return [
        AuditLogResponse(
            id=entry.id, actor_id=entry.actor_id,
            actor_name=entry.actor.full_name if entry.actor else None,
            action=entry.action, entity_type=entry.entity_type,
            entity_id=entry.entity_id, before=entry.before,
            after=entry.after, reason=entry.reason,
            created_at=entry.created_at,
        )
        for entry in entries
    ]


# ---------------------------------------------------------------------------
# Phase 3: technician profile, buildings board, reports, manual assign
# ---------------------------------------------------------------------------

@router.patch("/users/{user_id}/technician-profile", response_model=UserResponse)
def update_technician_profile_endpoint(
    user_id: int,
    data: TechnicianProfileUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    user = get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="المستخدم غير موجود")
    updated = _service_call(
        update_technician_profile, db, user, data.model_dump(), admin.id
    )
    if updated.availability.value != "on_leave":
        ticket_service.assign_waiting_tickets(db, actor_id=admin.id)
        db.refresh(updated)
    return updated


@router.patch("/users/{user_id}/availability", response_model=UserResponse)
def admin_set_availability(
    user_id: int,
    data: AvailabilityUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    user = get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="المستخدم غير موجود")
    return _service_call(
        set_availability, db, user, data.availability, admin.id
    )


@router.post("/tickets/{ticket_id}/assign-technician")
def manual_assign_technician(
    ticket_id: int,
    data: ManualAssignRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    ticket = _service_call(
        ticket_service.admin_assign_specific_ticket,
        db, ticket_id, admin.id, data.technician_id, data.reason,
        data.confirm_mismatch,
    )
    return ticket_response(ticket)


@router.get("/buildings")
def buildings_board(
    search: str | None = None,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return operations_service.buildings_board(db, search=search)


@router.get("/reports/performance")
def performance_report(
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return operations_service.performance_report(db, date_from, date_to)


@router.get("/reports/performance.csv")
def performance_report_csv(
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    report = operations_service.performance_report(db, date_from, date_to)
    return Response(
        content=operations_service.report_to_csv(report),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition":
                'attachment; filename="performance-report.csv"'
        },
    )


technician_router = APIRouter(prefix="/technician", tags=["Technician"])


@technician_router.get("/profile", response_model=UserResponse)
def my_technician_profile(
    technician: User = Depends(get_current_technician),
):
    return technician


@technician_router.patch("/availability", response_model=UserResponse)
def my_availability(
    data: AvailabilityUpdate,
    db: Session = Depends(get_db),
    technician: User = Depends(get_current_technician),
):
    return _service_call(
        set_availability, db, technician, data.availability, technician.id
    )


@technician_router.get("/schedule")
def my_schedule(
    db: Session = Depends(get_db),
    technician: User = Depends(get_current_technician),
):
    """Own upcoming commitments: accepted/in-progress tickets ordered
    by promised arrival, plus pending assignments awaiting response."""
    from app.models.ticket import Ticket as TicketModel
    from app.models.ticket import TicketStatus as Status

    tickets = (
        db.query(TicketModel)
        .filter(
            TicketModel.technician_id == technician.id,
            TicketModel.status.in_(
                [Status.ASSIGNED, Status.ACCEPTED, Status.IN_PROGRESS]
            ),
        )
        .all()
    )
    tickets.sort(
        key=lambda t: (
            t.arrival_at is None,
            t.arrival_at.isoformat() if t.arrival_at else "",
            t.id,
        )
    )
    return {
        "availability": technician.availability.value
        if hasattr(technician.availability, "value")
        else str(technician.availability),
        "commitments": [ticket_response(t) for t in tickets],
    }
