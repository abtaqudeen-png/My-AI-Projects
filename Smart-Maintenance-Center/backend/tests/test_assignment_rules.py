"""Assignment fairness, atomicity and concurrency at the service level."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.db.database import Base
from app.models.notification import Notification
from app.models.ticket import Ticket, TicketStatus
from app.models.ticket_assignment import AssignmentStatus, TicketAssignment
from app.models.ticket_history import TicketHistory
from app.models.user import User, UserRole
from app.schemas.ticket import TicketCreate
from app.services import notification_service, ticket_service
from app.services.errors import ServiceError
from helpers import make_customer, make_technician, ticket_payload


def make_ticket_data(title="بلاغ"):
    return TicketCreate(**ticket_payload(title=title))


def test_sequential_creation_rotates_fairly(db_session):
    tech1 = make_technician(db_session, "tech1")
    tech2 = make_technician(db_session, "tech2")
    customer = make_customer(db_session, "cust1")

    assigned_to = []
    for index in range(4):
        ticket = ticket_service.create_ticket(
            db_session, customer.id, make_ticket_data(f"بلاغ {index}")
        )
        assigned_to.append(ticket.technician_id)

    assert assigned_to.count(tech1.id) == 2
    assert assigned_to.count(tech2.id) == 2
    # Rotation: no technician receives two in a row while loads are equal.
    assert all(a != b for a, b in zip(assigned_to, assigned_to[1:]))


def test_least_loaded_wins_even_after_completion(db_session):
    tech1 = make_technician(db_session, "tech1")
    tech2 = make_technician(db_session, "tech2")
    customer = make_customer(db_session, "cust1")

    first = ticket_service.create_ticket(db_session, customer.id, make_ticket_data())
    second = ticket_service.create_ticket(db_session, customer.id, make_ticket_data())
    assert {first.technician_id, second.technician_id} == {tech1.id, tech2.id}

    # Complete the first ticket; its technician now has the lightest load.
    ticket_service.accept_ticket(db_session, first.id, first.technician_id)
    ticket_service.start_ticket(db_session, first.id, first.technician_id)
    ticket_service.complete_ticket(db_session, first.id, first.technician_id)

    third = ticket_service.create_ticket(db_session, customer.id, make_ticket_data())
    assert third.technician_id == first.technician_id


def test_reject_rolls_back_completely_on_failure(db_session, monkeypatch):
    """Reject + reassignment is one transaction: a failure mid-way leaves
    the original assignment untouched and creates no partial rows."""
    make_technician(db_session, "tech1")
    make_technician(db_session, "tech2")
    customer = make_customer(db_session, "cust1")
    ticket = ticket_service.create_ticket(db_session, customer.id, make_ticket_data())
    original_technician = ticket.technician_id

    def exploding_notify(*args, **kwargs):
        raise RuntimeError("simulated notification failure")

    monkeypatch.setattr(notification_service, "notify", exploding_notify)
    with pytest.raises(RuntimeError):
        ticket_service.reject_ticket(
            db_session, ticket.id, original_technician, "سبب الرفض"
        )
    monkeypatch.undo()

    db_session.expire_all()
    refreshed = db_session.get(Ticket, ticket.id)
    assert refreshed.status == TicketStatus.ASSIGNED
    assert refreshed.technician_id == original_technician

    assignments = (
        db_session.query(TicketAssignment)
        .filter(TicketAssignment.ticket_id == ticket.id)
        .all()
    )
    assert len(assignments) == 1
    assert assignments[0].status == AssignmentStatus.PENDING
    assert assignments[0].response_reason is None

    events = [
        entry.event_type.value
        for entry in db_session.query(TicketHistory)
        .filter(TicketHistory.ticket_id == ticket.id)
        .all()
    ]
    assert "rejected" not in events


def test_create_rolls_back_completely_on_failure(db_session, monkeypatch):
    make_technician(db_session, "tech1")
    customer = make_customer(db_session, "cust1")

    def exploding_notify(*args, **kwargs):
        raise RuntimeError("simulated notification failure")

    monkeypatch.setattr(notification_service, "notify", exploding_notify)
    with pytest.raises(RuntimeError):
        ticket_service.create_ticket(db_session, customer.id, make_ticket_data())
    monkeypatch.undo()

    db_session.expire_all()
    assert db_session.query(Ticket).count() == 0
    assert db_session.query(TicketAssignment).count() == 0
    assert db_session.query(Notification).count() == 0
    assert db_session.query(TicketHistory).count() == 0


def test_database_rejects_second_active_assignment(db_session):
    tech1 = make_technician(db_session, "tech1")
    tech2 = make_technician(db_session, "tech2")
    customer = make_customer(db_session, "cust1")
    ticket = ticket_service.create_ticket(db_session, customer.id, make_ticket_data())

    db_session.add(
        TicketAssignment(
            ticket_id=ticket.id,
            technician_id=tech2.id
            if ticket.technician_id == tech1.id
            else tech1.id,
            status=AssignmentStatus.PENDING,
        )
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


# ---------------------------------------------------------------------------
# Concurrency against a real file database (separate connections)
# ---------------------------------------------------------------------------

@pytest.fixture()
def file_db(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'concurrency.db'}",
        connect_args={"check_same_thread": False, "timeout": 30},
    )

    @event.listens_for(engine, "connect")
    def _pragmas(dbapi_connection, _record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA busy_timeout=30000")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(
        bind=engine, autocommit=False, autoflush=False
    )
    yield session_factory
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def seed_users(session_factory, technicians=2):
    with session_factory() as db:
        customer = make_customer(db, "cust1")
        techs = [
            make_technician(db, f"tech{i + 1}") for i in range(technicians)
        ]
        return customer.id, [tech.id for tech in techs]


def test_concurrent_creation_assigns_fairly_without_duplicates(file_db):
    customer_id, technician_ids = seed_users(file_db, technicians=2)
    barrier = Barrier(6)

    def create(index):
        with file_db() as db:
            barrier.wait()
            ticket = ticket_service.create_ticket(
                db, customer_id, make_ticket_data(f"بلاغ متزامن {index}")
            )
            return ticket.id, ticket.technician_id

    with ThreadPoolExecutor(max_workers=6) as executor:
        results = list(executor.map(create, range(6)))

    assert len({ticket_id for ticket_id, _ in results}) == 6
    counts = {tech_id: 0 for tech_id in technician_ids}
    for _, technician_id in results:
        counts[technician_id] += 1
    assert counts == {technician_ids[0]: 3, technician_ids[1]: 3}

    with file_db() as db:
        assert db.query(TicketAssignment).count() == 6
        assert (
            db.query(Ticket)
            .filter(Ticket.status == TicketStatus.ASSIGNED)
            .count()
            == 6
        )


def test_concurrent_reject_same_ticket_only_once(file_db):
    customer_id, technician_ids = seed_users(file_db, technicians=2)
    with file_db() as db:
        ticket = ticket_service.create_ticket(db, customer_id, make_ticket_data())
        ticket_id, first_technician = ticket.id, ticket.technician_id
    barrier = Barrier(2)

    def reject():
        with file_db() as db:
            barrier.wait()
            try:
                result = ticket_service.reject_ticket(
                    db, ticket_id, first_technician, "مشغول"
                )
                return ("ok", result.technician_id)
            except ServiceError as error:
                return ("error", error.status_code)

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _: reject(), range(2)))

    assert sorted(result[0] for result in results) == ["error", "ok"]
    with file_db() as db:
        assignments = (
            db.query(TicketAssignment)
            .filter(TicketAssignment.ticket_id == ticket_id)
            .order_by(TicketAssignment.id)
            .all()
        )
        # Exactly the rejected attempt plus one reassignment.
        assert [a.status for a in assignments] == [
            AssignmentStatus.REJECTED,
            AssignmentStatus.PENDING,
        ]
        refreshed = db.get(Ticket, ticket_id)
        assert refreshed.technician_id != first_technician
        assert refreshed.status == TicketStatus.ASSIGNED


def test_concurrent_cancel_and_reject_leave_consistent_state(file_db):
    customer_id, technician_ids = seed_users(file_db, technicians=2)
    with file_db() as db:
        ticket = ticket_service.create_ticket(db, customer_id, make_ticket_data())
        ticket_id, first_technician = ticket.id, ticket.technician_id
    barrier = Barrier(2)

    def cancel():
        with file_db() as db:
            barrier.wait()
            try:
                ticket_service.cancel_ticket(
                    db, ticket_id, customer_id, "لم أعد بحاجة للصيانة"
                )
                return "cancelled"
            except ServiceError:
                return "cancel-error"

    def reject():
        with file_db() as db:
            barrier.wait()
            try:
                ticket_service.reject_ticket(
                    db, ticket_id, first_technician, "مشغول"
                )
                return "rejected"
            except ServiceError:
                return "reject-error"

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [executor.submit(cancel), executor.submit(reject)]
        outcomes = [future.result() for future in futures]

    # Cancellation always succeeds eventually; rejection may win or lose the
    # race, but the final state must be cancelled with no active assignment.
    assert "cancelled" in outcomes
    with file_db() as db:
        refreshed = db.get(Ticket, ticket_id)
        assert refreshed.status == TicketStatus.CANCELLED
        active = (
            db.query(TicketAssignment)
            .filter(
                TicketAssignment.ticket_id == ticket_id,
                TicketAssignment.status.in_(
                    [AssignmentStatus.PENDING, AssignmentStatus.ACCEPTED]
                ),
            )
            .count()
        )
        assert active == 0
