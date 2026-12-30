from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.core.security import hash_password
from app.models.ticket import Ticket, TicketStatus
from app.models.ticket_assignment import AssignmentStatus, TicketAssignment
from app.models.ticket_rating import TicketRating
from app.models.notification import NotificationType
from app.models.user import TechnicianAvailability, User, UserRole
from app.services import notification_service, technician_profile
from app.services.assignment_service import OPEN_TICKET_STATUSES
from app.services.audit_service import record_audit
from app.services.errors import ServiceError


def create_managed_user(
    db: Session,
    username: str,
    full_name: str,
    password: str,
    role: UserRole,
    building_number: str | None = None,
    apartment_number: str | None = None,
    actor_id: int | None = None,
    profile: dict | None = None,
) -> User:
    if role not in (UserRole.CUSTOMER, UserRole.TECHNICIAN, UserRole.ADMIN):
        raise ValueError("دور المستخدم غير صالح")

    existing_user = (
        db.query(User)
        .filter(func.lower(User.username) == username.strip().lower())
        .first()
    )
    if existing_user:
        raise ValueError("اسم المستخدم مستخدم بالفعل")

    user = User(
        username=username,
        full_name=full_name,
        hashed_password=hash_password(password),
        role=role,
        is_active=True,
        building_number=building_number if role == UserRole.CUSTOMER else None,
        apartment_number=apartment_number if role == UserRole.CUSTOMER else None,
    )
    if role == UserRole.TECHNICIAN and profile:
        _apply_profile(user, profile)
    db.add(user)
    db.flush()
    record_audit(
        db, actor_id=actor_id, action="user.created",
        entity_type="user", entity_id=user.id,
        after={"username": user.username, "role": user.role.value,
               "is_active": True},
    )
    db.commit()
    db.refresh(user)
    return user


def get_users(db: Session, role: UserRole | None = None):
    query = db.query(User)
    if role is not None:
        query = query.filter(User.role == role)
    return query.order_by(User.id.asc()).all()


def get_user_by_id(db: Session, user_id: int):
    return db.query(User).filter(User.id == user_id).first()


def update_user_status(db: Session, user: User, is_active: bool,
                       actor_id: int | None = None) -> User:
    if user.role == UserRole.ADMIN and user.is_active and not is_active:
        active_admins = (
            db.query(User)
            .filter(User.role == UserRole.ADMIN, User.is_active.is_(True))
            .count()
        )
        if active_admins <= 1:
            raise ValueError("لا يمكن تعطيل آخر مدير نشط في النظام")

    was_active = user.is_active
    user.is_active = is_active
    record_audit(
        db, actor_id=actor_id,
        action="user.activated" if is_active else "user.deactivated",
        entity_type="user", entity_id=user.id,
        before={"is_active": was_active}, after={"is_active": is_active},
    )
    db.commit()
    db.refresh(user)
    return user


def reset_user_password(db: Session, user: User, new_password: str,
                        actor_id: int | None = None) -> User:
    user.hashed_password = hash_password(new_password)
    # Event only: the password value is never audited.
    record_audit(
        db, actor_id=actor_id, action="user.password_reset",
        entity_type="user", entity_id=user.id,
    )
    db.commit()
    db.refresh(user)
    return user


def list_assignments(
    db: Session,
    status: AssignmentStatus | None = None,
    technician_id: int | None = None,
    ticket_id: int | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[TicketAssignment]:
    """Full assignment/rejection/withdrawal log for the admin dashboard."""
    query = db.query(TicketAssignment).options(
        joinedload(TicketAssignment.technician),
        joinedload(TicketAssignment.ticket).joinedload(Ticket.customer),
    )
    if status is not None:
        query = query.filter(TicketAssignment.status == status)
    if technician_id is not None:
        query = query.filter(TicketAssignment.technician_id == technician_id)
    if ticket_id is not None:
        query = query.filter(TicketAssignment.ticket_id == ticket_id)
    return (
        query.order_by(TicketAssignment.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )


def get_admin_stats(db: Session) -> dict:
    def count_users(role: UserRole | None = None, active: bool | None = None) -> int:
        query = db.query(func.count(User.id))
        if role is not None:
            query = query.filter(User.role == role)
        if active is not None:
            query = query.filter(User.is_active.is_(active))
        return query.scalar() or 0

    tickets_by_status = {
        status.value: 0 for status in TicketStatus
    }
    for status, count in (
        db.query(Ticket.status, func.count(Ticket.id))
        .group_by(Ticket.status)
        .all()
    ):
        tickets_by_status[status.value] = count

    assignments_by_status = {status.value: 0 for status in AssignmentStatus}
    for status, count in (
        db.query(TicketAssignment.status, func.count(TicketAssignment.id))
        .group_by(TicketAssignment.status)
        .all()
    ):
        assignments_by_status[status.value] = count

    technicians = (
        db.query(User)
        .filter(User.role == UserRole.TECHNICIAN)
        .order_by(User.id.asc())
        .all()
    )

    def ticket_count(technician_id: int, statuses) -> int:
        return (
            db.query(func.count(Ticket.id))
            .filter(
                Ticket.technician_id == technician_id,
                Ticket.status.in_(statuses),
            )
            .scalar()
            or 0
        )

    def assignment_count(technician_id: int, status: AssignmentStatus) -> int:
        return (
            db.query(func.count(TicketAssignment.id))
            .filter(
                TicketAssignment.technician_id == technician_id,
                TicketAssignment.status == status,
            )
            .scalar()
            or 0
        )

    rating_rows = (
        db.query(
            TicketRating.technician_id,
            func.count(TicketRating.id),
            func.avg(TicketRating.stars),
        )
        .group_by(TicketRating.technician_id)
        .all()
    )
    ratings_by_technician = {
        technician_id: (count, round(float(average), 2) if average else None)
        for technician_id, count, average in rating_rows
        if technician_id is not None
    }
    ratings_count = sum(count for _, count, _ in rating_rows)
    ratings_average = None
    if ratings_count:
        total_stars = (
            db.query(func.sum(TicketRating.stars)).scalar() or 0
        )
        ratings_average = round(total_stars / ratings_count, 2)

    workloads = [
        {
            "technician_id": technician.id,
            "username": technician.username,
            "full_name": technician.full_name,
            "is_active": technician.is_active,
            "open_tickets": ticket_count(technician.id, OPEN_TICKET_STATUSES),
            "completed_tickets": ticket_count(
                technician.id, [TicketStatus.COMPLETED]
            ),
            "rejected_assignments": assignment_count(
                technician.id, AssignmentStatus.REJECTED
            ),
            "withdrawn_assignments": assignment_count(
                technician.id, AssignmentStatus.WITHDRAWN
            ),
            "rating_count": ratings_by_technician.get(
                technician.id, (0, None)
            )[0],
            "rating_average": ratings_by_technician.get(
                technician.id, (0, None)
            )[1],
        }
        for technician in technicians
    ]

    return {
        "total_users": count_users(),
        "active_users": count_users(active=True),
        "admins": count_users(UserRole.ADMIN),
        "technicians": count_users(UserRole.TECHNICIAN),
        "active_technicians": count_users(UserRole.TECHNICIAN, active=True),
        "customers": count_users(UserRole.CUSTOMER),
        "total_tickets": sum(tickets_by_status.values()),
        "tickets_by_status": tickets_by_status,
        "waiting_assignment": tickets_by_status[TicketStatus.NEW.value],
        "open_tickets": sum(
            tickets_by_status[status.value] for status in OPEN_TICKET_STATUSES
        ),
        "completed_tickets": tickets_by_status[TicketStatus.COMPLETED.value],
        "cancelled_tickets": tickets_by_status[TicketStatus.CANCELLED.value],
        "ratings_count": ratings_count,
        "ratings_average": ratings_average,
        "total_assignments": sum(assignments_by_status.values()),
        "assignments_by_status": assignments_by_status,
        "technician_workloads": workloads,
    }


def _apply_profile(user: User, profile: dict) -> None:
    """Validate + apply a technician profile dict (no commit)."""
    availability_raw = str(profile.get("availability") or "available")
    try:
        availability = TechnicianAvailability(availability_raw)
    except ValueError:
        raise ServiceError(422, "حالة التوفر يجب أن تكون: متاح/مشغول/إجازة")
    cleaned = technician_profile.validate_profile(
        specialties=profile.get("specialties"),
        zones=profile.get("zones"),
        work_days=profile.get("work_days"),
        work_start=profile.get("work_start"),
        work_end=profile.get("work_end"),
        max_open_tickets=profile.get("max_open_tickets"),
    )
    for field, value in cleaned.items():
        setattr(user, field, value)
    user.availability = availability


def update_technician_profile(
    db: Session, user: User, profile: dict, actor_id: int
) -> User:
    if user.role != UserRole.TECHNICIAN:
        raise ServiceError(422, "ملف التخصص والجدول للفنيين فقط")
    before = technician_profile.profile_dict(user)
    was_on_leave = (
        technician_profile.availability_of(user)
        == TechnicianAvailability.ON_LEAVE
    )
    _apply_profile(user, profile)
    after = technician_profile.profile_dict(user)
    record_audit(
        db, actor_id=actor_id, action="technician.profile_updated",
        entity_type="user", entity_id=user.id,
        before=before, after=after,
    )
    db.commit()
    db.refresh(user)
    _after_availability_change(db, user, was_on_leave, actor_id)
    return user


def set_availability(
    db: Session, user: User, availability_raw: str, actor_id: int
) -> User:
    """Availability only; admin for any technician, technician for self
    (enforced by the API layer)."""
    if user.role != UserRole.TECHNICIAN:
        raise ServiceError(422, "حالة التوفر للفنيين فقط")
    try:
        availability = TechnicianAvailability(str(availability_raw))
    except ValueError:
        raise ServiceError(422, "حالة التوفر يجب أن تكون: متاح/مشغول/إجازة")
    before = technician_profile.availability_of(user)
    was_on_leave = before == TechnicianAvailability.ON_LEAVE
    user.availability = availability
    record_audit(
        db, actor_id=actor_id, action="technician.availability_changed",
        entity_type="user", entity_id=user.id,
        before={"availability": before.value},
        after={"availability": availability.value},
    )
    db.commit()
    db.refresh(user)
    _after_availability_change(db, user, was_on_leave, actor_id)
    return user


def _after_availability_change(
    db: Session, user: User, was_on_leave: bool, actor_id: int
) -> None:
    """Leave with open tickets alerts admins (tickets stay assigned;
    admin reassigns manually or in bulk — never silently dropped).
    Returning from leave retries waiting tickets."""
    now_on_leave = (
        technician_profile.availability_of(user)
        == TechnicianAvailability.ON_LEAVE
    )
    if now_on_leave and not was_on_leave:
        open_count = (
            db.query(func.count(Ticket.id))
            .filter(
                Ticket.technician_id == user.id,
                Ticket.status.in_(OPEN_TICKET_STATUSES),
            )
            .scalar()
            or 0
        )
        if open_count:
            notification_service.notify_admins(
                db, NotificationType.TICKET_WAITING,
                "فني في إجازة ولديه بلاغات مفتوحة",
                f"الفني {user.full_name} صار في إجازة ولديه "
                f"{open_count} بلاغًا مفتوحًا؛ راجعها وأعد إسنادها "
                "عند الحاجة.",
                exclude_user_id=actor_id,
            )
            db.commit()
    elif was_on_leave and not now_on_leave:
        from app.services import ticket_service

        ticket_service.assign_waiting_tickets(db, actor_id=actor_id)
