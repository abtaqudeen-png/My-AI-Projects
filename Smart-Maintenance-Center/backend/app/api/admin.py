from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.user import User, UserRole
from app.schemas.admin import (
    AdminUserCreate,
    PasswordReset,
    UserStatusUpdate,
)
from app.schemas.user import UserResponse
from app.core.permissions import get_current_admin
from app.services.admin_service import (
    create_managed_user,
    get_users,
    get_user_by_id,
    update_user_status,
    reset_user_password,
)


router = APIRouter(prefix="/admin", tags=["Admin Management"])


@router.post(
    "/users/customers",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_customer(
    data: AdminUserCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    try:
        return create_managed_user(
            db=db,
            username=data.username,
            full_name=data.full_name,
            password=data.password,
            role=UserRole.CUSTOMER,
        )
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error))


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
    try:
        return create_managed_user(
            db=db,
            username=data.username,
            full_name=data.full_name,
            password=data.password,
            role=UserRole.TECHNICIAN,
        )
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error))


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
    try:
        return create_managed_user(
            db=db,
            username=data.username,
            full_name=data.full_name,
            password=data.password,
            role=UserRole.ADMIN,
        )
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error))


@router.get("/users", response_model=list[UserResponse])
def list_users(
    role: UserRole | None = None,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return get_users(db=db, role=role)


@router.patch("/users/{user_id}/status", response_model=UserResponse)
def change_user_status(
    user_id: int,
    data: UserStatusUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    user = get_user_by_id(db, user_id)

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found",
        )

    if user.id == admin.id and not data.is_active:
        raise HTTPException(
            status_code=400,
            detail="You cannot deactivate your own account",
        )

    if (
        user.role == UserRole.ADMIN
        and user.is_active
        and not data.is_active
    ):
        active_admins = (
            db.query(User)
            .filter(
                User.role == UserRole.ADMIN,
                User.is_active.is_(True),
            )
            .count()
        )

        if active_admins <= 1:
            raise HTTPException(
                status_code=400,
                detail="Cannot deactivate the last active admin",
            )

    try:
        return update_user_status(
            db=db,
            user=user,
            is_active=data.is_active,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

@router.patch("/users/{user_id}/password", response_model=UserResponse)
def change_user_password(
    user_id: int,
    data: PasswordReset,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    user = get_user_by_id(db, user_id)

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return reset_user_password(
        db=db,
        user=user,
        new_password=data.new_password,
    )