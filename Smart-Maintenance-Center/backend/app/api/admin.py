from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.serializers import assignment_response
from app.core.permissions import get_current_admin
from app.db.database import get_db
from app.models.ticket_assignment import AssignmentStatus
from app.models.user import User, UserRole
from app.schemas.admin import (
    AdminCustomerCreate,
    AdminStatsResponse,
    AdminUserCreate,
    PasswordReset,
    UserStatusUpdate,
)
from app.schemas.ticket import AssignmentResponse
from app.schemas.user import UserResponse
from app.services import emergency_service, ticket_service
from app.services.admin_service import (
    create_managed_user,
    get_admin_stats,
    get_user_by_id,
    get_users,
    list_assignments,
    reset_user_password,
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
        )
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
    data: AdminUserCreate,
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
        user = update_user_status(db=db, user=user, is_active=data.is_active)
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
    return reset_user_password(db=db, user=user, new_password=data.new_password)


@router.get("/stats", response_model=AdminStatsResponse)
def admin_stats(
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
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
