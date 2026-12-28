"""Authentication.

Login failure policy (no account enumeration):
- unknown username and wrong password return the identical generic Arabic
  message, and a dummy hash verification keeps timing similar;
- only after the password is proven correct do we reveal that the account
  is disabled, or that the role selected in the UI does not match the
  account's real role.
"""

from datetime import timedelta

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import settings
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
    # Usernames are matched case-insensitively ("Customer" must not fail
    # where "customer" succeeds); creation rejects case-only duplicates.
    return (
        db.query(User)
        .filter(func.lower(User.username) == username.strip().lower())
        .first()
    )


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

    # Demo sessions last a working day so switching between the three
    # demo roles during a portfolio walkthrough never hits the short
    # production expiry; real deployments keep the configured expiry.
    expires_delta = None
    if settings.DEMO_MODE and settings.ACCESS_TOKEN_EXPIRE_MINUTES < 12 * 60:
        expires_delta = timedelta(hours=12)
    access_token = create_access_token(
        subject=f"user:{user.username}",
        expires_delta=expires_delta,
        role=user.role.value,
    )
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user,
    }


# ---------------------------------------------------------------------------
# Self-service account (customer smoothness): profile, password,
# notification preferences. Any role may manage its own account;
# building/apartment stay admin-set and are not accepted here.
# ---------------------------------------------------------------------------

def update_profile(db: Session, user_id: int, data) -> User:
    from app.services.audit_service import record_audit
    from app.services.transactions import write_transaction

    fields = data.model_dump(exclude_unset=True)
    if not fields:
        raise ServiceError(422, "لا توجد بيانات لتحديثها")
    if "full_name" in fields and not fields["full_name"]:
        raise ServiceError(422, "الاسم الكامل مطلوب")
    with write_transaction(db):
        user = db.get(User, user_id)
        if user is None:
            raise ServiceError(404, "الحساب غير موجود")
        before = {"full_name": user.full_name, "phone": user.phone}
        if "full_name" in fields:
            user.full_name = fields["full_name"]
        if "phone" in fields:
            user.phone = fields["phone"]
        db.flush()
        record_audit(
            db, actor_id=user.id, action="user.profile_updated",
            entity_type="user", entity_id=user.id,
            before=before,
            after={"full_name": user.full_name, "phone": user.phone},
        )
        updated_id = user.id
    return db.get(User, updated_id)


def change_password(db: Session, user_id: int, data) -> None:
    from app.services.audit_service import record_audit
    from app.services.transactions import write_transaction

    with write_transaction(db):
        user = db.get(User, user_id)
        if user is None:
            raise ServiceError(404, "الحساب غير موجود")
        if not verify_password(data.current_password, user.hashed_password):
            raise ServiceError(400, "كلمة المرور الحالية غير صحيحة")
        if data.new_password == data.current_password:
            raise ServiceError(
                400, "كلمة المرور الجديدة مطابقة للحالية؛ اختر كلمة مختلفة"
            )
        user.hashed_password = hash_password(data.new_password)
        db.flush()
        # Event only: password values are never audited.
        record_audit(
            db, actor_id=user.id, action="user.password_changed",
            entity_type="user", entity_id=user.id,
        )


def update_notification_preferences(db: Session, user_id: int, data) -> User:
    from app.services.audit_service import record_audit
    from app.services.transactions import write_transaction

    fields = data.model_dump(exclude_unset=True)
    if not fields:
        raise ServiceError(422, "لا توجد تفضيلات لتحديثها")
    keys = (
        "notify_ticket_updates", "notify_comments", "notify_preventive",
    )
    with write_transaction(db):
        user = db.get(User, user_id)
        if user is None:
            raise ServiceError(404, "الحساب غير موجود")
        before = {key: bool(getattr(user, key)) for key in keys}
        for key, value in fields.items():
            if value is not None:
                setattr(user, key, bool(value))
        db.flush()
        record_audit(
            db, actor_id=user.id,
            action="user.notification_preferences_updated",
            entity_type="user", entity_id=user.id,
            before=before,
            after={key: bool(getattr(user, key)) for key in keys},
        )
        updated_id = user.id
    return db.get(User, updated_id)
