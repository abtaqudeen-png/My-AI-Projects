
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.user import User, UserRole


def create_managed_user(
    db: Session,
    username: str,
    full_name: str,
    password: str,
    role: UserRole,
) -> User:

    if role not in (
        UserRole.CUSTOMER,
        UserRole.TECHNICIAN,
        UserRole.ADMIN,
    ):
        raise ValueError("Invalid user role")

    existing_user = (
        db.query(User)
        .filter(User.username == username)
        .first()
    )

    if existing_user:
        raise ValueError("Username already exists")

    user = User(
        username=username,
        full_name=full_name,
        hashed_password=hash_password(password),
        role=role,
        is_active=True,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


def get_users(
    db: Session,
    role: UserRole | None = None,
):
    query = db.query(User)

    if role is not None:
        query = query.filter(User.role == role)

    return query.order_by(User.id.asc()).all()


def get_user_by_id(
    db: Session,
    user_id: int,
):
    return db.query(User).filter(User.id == user_id).first()


def update_user_status(
    db: Session,
    user: User,
    is_active: bool,
) -> User:

    if (
        user.role == UserRole.ADMIN
        and user.is_active
        and not is_active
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
            raise ValueError(
                "Cannot deactivate the last active admin"
            )

    user.is_active = is_active

    db.commit()
    db.refresh(user)

    return user

def reset_user_password(
    db: Session,
    user: User,
    new_password: str,
) -> User:

    user.hashed_password = hash_password(new_password)

    db.commit()
    db.refresh(user)

    return user
