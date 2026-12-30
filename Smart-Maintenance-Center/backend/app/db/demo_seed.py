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
from app.models.costs import CostKind, CostStatus, Part, TicketCostEntry
from app.models.preventive import FrequencyKind, PreventivePlan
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


_RACE_MARKERS = (
    "unique constraint",
    "already exists",
    "database is locked",
    "database table is locked",
    "busy",
)


def seed_demo_data(db: Session | None = None) -> None:
    """Seed, tolerating concurrent cold starts on a shared database.

    Several serverless instances may seed the same Turso database at
    once: the loser of a unique-constraint race rolls back and retries,
    and its next pass finds the winner's rows and simply re-asserts
    them. Only race-shaped errors are retried; anything else raises.
    """
    import time

    owns_session = db is None
    if owns_session:
        db = SessionLocal()
    try:
        for attempt in range(8):
            try:
                _seed_once(db)
                return
            except Exception as exc:
                db.rollback()
                if attempt == 7 or not any(
                    marker in str(exc).lower() for marker in _RACE_MARKERS
                ):
                    raise
                time.sleep(0.15 * (attempt + 1))
    finally:
        if owns_session:
            db.close()


def _seed_once(db: Session) -> None:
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

        demo_ticket = db.query(Ticket).first()
        if demo_ticket is None:
            demo_ticket = Ticket(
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
                rules_category="السباكة",
            )
            # Persist the experimental ML suggestion on the demo
            # ticket too (suggestion only; rules decided above).
            try:
                from app.ai.classifier import classify as ml_classify

                ml = ml_classify(demo_ticket.description)
            except Exception:
                ml = None
            if ml:
                demo_ticket.ml_category = ml["category"]
                demo_ticket.ml_category_ar = ml["category_ar"]
                demo_ticket.ml_confidence = ml["confidence"]
                demo_ticket.ml_low_confidence = ml["low_confidence"]
                demo_ticket.ml_model_version = ml["model_version"]
            db.add(demo_ticket)
            db.flush()

        # Phase 4 demo data (repairing, idempotent by title/name):
        # one preventive plan, one catalog part, one draft cost entry.
        from datetime import datetime, timedelta, timezone

        if (
            db.query(PreventivePlan)
            .filter(PreventivePlan.title == "فحص التكييف الدوري (تجريبي)")
            .first()
            is None
        ):
            db.add(
                PreventivePlan(
                    title="فحص التكييف الدوري (تجريبي)",
                    maintenance_type="التكييف",
                    building_number="1",
                    apartment_number="101",
                    customer_id=users[UserRole.CUSTOMER].id,
                    frequency_kind=FrequencyKind.QUARTERLY,
                    interval_days=90,
                    next_due_at=datetime.now(timezone.utc)
                    + timedelta(days=7),
                    preferred_technician_id=users[UserRole.TECHNICIAN].id,
                    checklist="تنظيف الفلاتر، فحص التبريد والتسرب",
                    notes="خطة تجريبية للعرض فقط",
                    is_active=True,
                    created_by=users[UserRole.ADMIN].id,
                )
            )
        demo_part = (
            db.query(Part).filter(Part.name == "وصلة سباكة (تجريبية)").first()
        )
        if demo_part is None:
            demo_part = Part(
                name="وصلة سباكة (تجريبية)",
                default_price_halalas=2500,
                stock_qty=10,
                low_stock_threshold=2,
                is_active=True,
            )
            db.add(demo_part)
            db.flush()
        if (
            db.query(TicketCostEntry)
            .filter(TicketCostEntry.ticket_id == demo_ticket.id)
            .count()
            == 0
        ):
            db.add(
                TicketCostEntry(
                    ticket_id=demo_ticket.id,
                    kind=CostKind.PART,
                    part_id=demo_part.id,
                    description="وصلة سباكة (تجريبية)",
                    quantity=1,
                    unit_price_halalas=2500,
                    total_halalas=2500,
                    status=CostStatus.DRAFT,
                    created_by=users[UserRole.ADMIN].id,
                )
            )
        db.commit()
    except Exception:
        db.rollback()
        raise
