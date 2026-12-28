import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.database import get_db
from app.models.user import User
from app.schemas.user import (
    NotificationPreferencesUpdate,
    PasswordChange,
    ProfileUpdate,
    UserLogin,
    UserResponse,
)
from app.services import auth_service
from app.services.auth_service import login_user
from app.services.errors import ServiceError

router = APIRouter(prefix="/auth", tags=["Authentication"])

bearer_scheme = HTTPBearer(auto_error=False)


@router.post("/login")
def login(credentials: UserLogin, db: Session = Depends(get_db)):
    try:
        result = login_user(
            db=db,
            username=credentials.username,
            password=credentials.password,
            role=credentials.role,
        )
    except ServiceError as error:
        raise HTTPException(
            status_code=error.status_code,
            detail=error.detail,
            headers={"WWW-Authenticate": "Bearer"}
            if error.status_code == status.HTTP_401_UNAUTHORIZED
            else None,
        )

    return {
        "access_token": result["access_token"],
        "token_type": result["token_type"],
        "user": UserResponse.model_validate(result["user"]),
    }


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="يلزم تسجيل الدخول للوصول إلى هذا المورد",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
        )
        subject = str(payload.get("sub") or "")
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="جلسة الدخول غير صالحة أو منتهية، يرجى تسجيل الدخول مجددًا",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Current tokens carry "user:<username>" (stable across demo DB
    # reseeds); legacy numeric-id tokens are still accepted.
    if subject.startswith("user:"):
        user = (
            db.query(User).filter(User.username == subject[len("user:"):]).first()
        )
    elif subject.isdigit():
        user = db.query(User).filter(User.id == int(subject)).first()
    else:
        user = None
    # A role claim that no longer matches the account means the account
    # changed under this session; force a fresh login instead of
    # silently continuing with different permissions.
    claimed_role = payload.get("role")
    if user is not None and claimed_role and claimed_role != user.role.value:
        user = None
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="جلسة الدخول غير صالحة أو منتهية، يرجى تسجيل الدخول مجددًا",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="هذا الحساب معطّل، يرجى التواصل مع الإدارة",
        )
    return user


@router.get("/me", response_model=UserResponse)
def get_my_profile(current_user: User = Depends(get_current_user)):
    return current_user


def _call(func, *args):
    try:
        return func(*args)
    except ServiceError as error:
        raise HTTPException(
            status_code=error.status_code, detail=error.detail
        )


@router.patch("/me/profile", response_model=UserResponse)
def update_my_profile(
    data: ProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Own full_name/phone only; building/apartment are admin-set."""
    return _call(auth_service.update_profile, db, current_user.id, data)


@router.post("/me/password")
def change_my_password(
    data: PasswordChange,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _call(auth_service.change_password, db, current_user.id, data)
    return {"message": "تم تغيير كلمة المرور بنجاح"}


@router.patch("/me/notification-preferences", response_model=UserResponse)
def update_my_notification_preferences(
    data: NotificationPreferencesUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return _call(
        auth_service.update_notification_preferences,
        db, current_user.id, data,
    )


@router.get("/demo-accounts")
def demo_accounts():
    """Documented demo logins for the portfolio walkthrough.

    Only exposed while DEMO_MODE is on; a real deployment returns
    ``enabled: false`` and no credentials at all.
    """
    if not settings.DEMO_MODE:
        return {"enabled": False, "accounts": []}
    from app.db.demo_seed import DEMO_ACCOUNTS

    return {
        "enabled": True,
        "accounts": [
            {
                "username": username,
                "full_name": full_name,
                "role": role.value,
                "password": password,
            }
            for username, full_name, role, password in DEMO_ACCOUNTS
        ],
    }
