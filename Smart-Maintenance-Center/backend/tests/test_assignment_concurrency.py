
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.database import Base
from app.models.user import User, UserRole
from app.models.ticket import Ticket, TicketStatus
from app.models.ticket_assignment import TicketAssignment
from app.services.assignment_service import assign_ticket


def test_concurrent_assignment_does_not_assign_ticket_twice(tmp_path):
    database_path = tmp_path / "concurrency_test.db"

    engine = create_engine(
        f"sqlite:///{database_path}",
        connect_args={
            "check_same_thread": False,
            "timeout": 10,
        },
    )

    SessionLocal = sessionmaker(
        bind=engine,
        autocommit=False,
        autoflush=False,
    )

    Base.metadata.create_all(bind=engine)

    try:
        with SessionLocal() as db:
            customer = User(
                username="concurrent_customer",
                full_name="Customer",
                hashed_password="test_password",
                role=UserRole.CUSTOMER,
                is_active=True,
            )

            technician = User(
                username="concurrent_technician",
                full_name="Technician",
                hashed_password="test_password",
                role=UserRole.TECHNICIAN,
                is_active=True,
            )

            db.add_all([customer, technician])
            db.flush()

            ticket = Ticket(
                title="Concurrent test",
                description="Testing concurrent assignment",
                maintenance_type="plumbing",
                building_number="10",
                apartment_number="5",
                customer_id=customer.id,
                status=TicketStatus.NEW,
            )

            db.add(ticket)
            db.commit()

            ticket_id = ticket.id
            technician_id = technician.id

        barrier = Barrier(2)

        def assign_from_separate_session():
            with SessionLocal() as db:
                ticket = db.get(Ticket, ticket_id)

                barrier.wait()

                assignment = assign_ticket(db, ticket)

                return (
                    assignment.id
                    if assignment is not None
                    else None
                )

        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [
                executor.submit(assign_from_separate_session)
                for _ in range(2)
            ]

            results = [future.result() for future in futures]

        with SessionLocal() as db:
            ticket = db.get(Ticket, ticket_id)

            assignments_count = (
                db.query(TicketAssignment)
                .filter(TicketAssignment.ticket_id == ticket_id)
                .count()
            )

            assert ticket.status == TicketStatus.ASSIGNED
            assert ticket.technician_id == technician_id
            assert assignments_count == 1
            assert sum(result is not None for result in results) == 1

    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
