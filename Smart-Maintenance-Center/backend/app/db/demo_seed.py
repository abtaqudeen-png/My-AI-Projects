"""Demo seed data for ephemeral deployments (e.g. Vercel serverless).

Only runs when DEMO_MODE=true. The database on such deployments lives in
/tmp and is lost on cold starts, so the demo accounts (and one sample
ticket) are recreated automatically whenever the database is empty.
Never enable DEMO_MODE on a deployment holding real data: the demo
passwords below are public, documented demo credentials.
"""

import os

from app.core.security import hash_password
from app.db.database import SessionLocal
from app.models.ticket import Ticket, TicketPriority, TicketSeverity, TicketStatus
from app.models.user import User, UserRole

DEMO_ACCOUNTS = [
    # username, full name, role, env var overriding the demo password, default
    ("admin", "مدير النظام (تجريبي)", UserRole.ADMIN,
     "DEMO_ADMIN_PASSWORD", "Admin@123456"),
    ("technician", "فني الصيانة (تجريبي)", UserRole.TECHNICIAN,
     "DEMO_TECHNICIAN_PASSWORD", "Tech@123456"),
    ("customer", "عميل تجريبي", UserRole.CUSTOMER,
     "DEMO_CUSTOMER_PASSWORD", "Customer@123456"),
]


def seed_demo_data() -> None:
    db = SessionLocal()
    try:
        users = {}
        for username, full_name, role, env_var, default_password in DEMO_ACCOUNTS:
            user = db.query(User).filter(User.username == username).first()
            if user is None:
                user = User(
                    username=username,
                    full_name=full_name,
                    hashed_password=hash_password(
                        os.environ.get(env_var, default_password)
                    ),
                    role=role,
                    is_active=True,
                    building_number="1" if role == UserRole.CUSTOMER else None,
                    apartment_number="101" if role == UserRole.CUSTOMER else None,
                )
                db.add(user)
                db.flush()
            elif role == UserRole.CUSTOMER and not user.building_number:
                user.building_number = "1"
                user.apartment_number = "101"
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
                    status=TicketStatus.NEW,
                    customer_id=users[UserRole.CUSTOMER].id,
                )
            )
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
