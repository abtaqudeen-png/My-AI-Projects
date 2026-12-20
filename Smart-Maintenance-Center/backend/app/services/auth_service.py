"""Authentication.

Login failure policy (no account enumeration):
- unknown username and wrong password return the identical generic Arabic
  message, and a dummy hash verification keeps timing similar;
- only after the password is proven correct do we reveal that the account
  is disabled, or that the role selected in the UI does not match the
  account's real role.
"""

from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User, UserRole
from app.schemas.user import UserCreate
from app.services.errors import ServiceError

INVALID_CREDENTIALS = "اسم المستخدم أو كلمة المرور غير صحيحة"

_dummy_hash: str | None = None


def _get_dummy_hash() -> str:
    global _dummy_hash
    if _dummy_hash is None:
        _dummy_hash = hash_password("dummy-password-for-timing-equalization")
    return _dummy_hash


def get_user_by_username(db: Session, username: str):
    return db.query(User).filter(User.username == username).first()


def create_user(db: Session, user_data: UserCreate) -> User:
    existing_user = get_user_by_username(db, user_data.username)
    if existing_user:
        raise ValueError("اسم المستخدم مستخدم بالفعل")

    user = User(
        username=user_data.username,
        full_name=user_data.full_name,
        hashed_password=hash_password(user_data.password),
        role=user_data.role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, username: str, password: str) -> User:
    """Verify credentials only. Raises ServiceError with a generic message."""
    user = get_user_by_username(db, username)
    if user is None:
        verify_password(password, _get_dummy_hash())
        raise ServiceError(401, INVALID_CREDENTIALS)
    if not verify_password(password, user.hashed_password):
        raise ServiceError(401, INVALID_CREDENTIALS)
    return user


ROLE_LABELS = {
    UserRole.ADMIN: "مدير",
    UserRole.TECHNICIAN: "فني",
    UserRole.CUSTOMER: "عميل",
}


def login_user(
    db: Session,
    username: str,
    password: str,
    role: UserRole | None = None,
) -> dict:
    user = authenticate_user(db, username, password)

    if not user.is_active:
        raise ServiceError(
            403, "هذا الحساب معطّل، يرجى التواصل مع الإدارة"
        )

    if role is not None and user.role != role:
        raise ServiceError(
            403,
            "الدور المختار لا يطابق دور هذا الحساب؛ "
            f"هذا الحساب مسجل بدور «{ROLE_LABELS[user.role]}»، "
            "يرجى اختيار الدور الصحيح ثم إعادة المحاولة",
        )

    access_token = create_access_token(subject=str(user.id))
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user,
    }
