"""Demo seed data for ephemeral deployments (e.g. Vercel serverless).

Only runs when DEMO_MODE=true. The database on such deployments lives in
/tmp and is lost on cold starts, so the demo accounts (and one sample
ticket) are recreated automatically whenever the database is empty.
Never enable DEMO_MODE on a deployment holding real data: the demo
passwords below are public, documented demo credentials.

The seed is intentionally *repairing*, not create-only: on every cold
start it re-asserts the three documented demo accounts (role, active
flag, customer residence and password). A changed demo password, a
disabled demo account, or a stale DEMO_*_PASSWORD environment override
can therefore never lock the portfolio demo out of one of its roles --
which is exactly what previously made the customer login fail while
admin/technician still worked.
"""

from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.db.database import SessionLocal
from app.models.ticket import Ticket, TicketPriority, TicketSeverity, TicketStatus
from app.models.user import TechnicianAvailability, User, UserRole

# username, full name, role, documented demo password.
# One easy shared password for all three demo roles so a portfolio
# visitor/recruiter can sign in without hunting for credentials; it
# still satisfies the normal 8-character login minimum, and it only
# exists while DEMO_MODE is on.
DEMO_PASSWORD = "12345678"
DEMO_ACCOUNTS = [
    ("admin", "مدير النظام (تجريبي)", UserRole.ADMIN, DEMO_PASSWORD),
    ("technician", "فني الصيانة (تجريبي)", UserRole.TECHNICIAN, DEMO_PASSWORD),
    ("customer", "عميل تجريبي", UserRole.CUSTOMER, DEMO_PASSWORD),
]


def seed_demo_data(db: Session | None = None) -> None:
    owns_session = db is None
    if owns_session:
        db = SessionLocal()
    try:
        users = {}
        for username, full_name, role, password in DEMO_ACCOUNTS:
            user = db.query(User).filter(User.username == username).first()
            if user is None:
                user = User(username=username)
                db.add(user)
            user.full_name = full_name
            user.role = role
            user.is_active = True
            if role == UserRole.CUSTOMER:
                user.building_number = "1"
                user.apartment_number = "101"
            if role == UserRole.TECHNICIAN:
                # Demo profile so matching is visible: plumbing /
                # electrical / HVAC specialist covering building 1,
                # every day, effectively all hours.
                import json

                user.specialties = json.dumps(
                    ["السباكة", "الكهرباء", "التكييف"], ensure_ascii=False
                )
                user.zones = json.dumps(["1"], ensure_ascii=False)
                user.work_days = json.dumps([0, 1, 2, 3, 4, 5, 6])
                user.work_start = "00:00"
                user.work_end = "23:59"
                user.availability = TechnicianAvailability.AVAILABLE
                user.max_open_tickets = 10
            # Repair a drifted/changed demo password; verify first so a
            # healthy cold start does not pay for three Argon2 hashes.
            try:
                password_ok = bool(user.hashed_password) and verify_password(
                    password, user.hashed_password
                )
            except Exception:
                password_ok = False
            if not password_ok:
                user.hashed_password = hash_password(password)
            db.flush()
            users[role] = user

        if db.query(Ticket).count() == 0:
            db.add(
                Ticket(
                    title="تسرب مياه في الحمام",
                    description="يوجد تسرب مياه أسفل المغسلة منذ الصباح، "
                    "ويزداد عند فتح الصنبور. (بلاغ تجريبي)",
                    maintenance_type="السباكة",
                    building_number="1",
                    apartment_number="101",
                    fault_location="الحمام",
                    started_since="منذ الصباح",
                    severity=TicketSeverity.MEDIUM,
                    priority=TicketPriority.NORMAL,
                    severity_floor=TicketSeverity.MEDIUM,
                    classification_source="system_rules",
                    status=TicketStatus.NEW,
                    customer_id=users[UserRole.CUSTOMER].id,
                )
            )
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        if owns_session:
            db.close()
