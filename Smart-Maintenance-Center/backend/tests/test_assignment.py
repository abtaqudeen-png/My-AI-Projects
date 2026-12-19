
from datetime import datetime

from app.models.user import User, UserRole
from app.models.ticket import Ticket, TicketStatus
from app.models.ticket_assignment import (
    TicketAssignment,
    AssignmentStatus,
)
from app.services.assignment_service import assign_ticket


def create_user(db, username, role, is_active=True):
    user = User(
        username=username,
        full_name=username,
        hashed_password="test_hashed_password",
        role=role,
        is_active=is_active,
    )
    db.add(user)
    db.flush()
    return user


def create_ticket(db, customer, technician=None, status=TicketStatus.NEW):
    ticket = Ticket(
        title="Water leakage",
        description="Water leakage in the apartment",
        maintenance_type="plumbing",
        building_number="10",
        apartment_number="5",
        customer_id=customer.id,
        technician_id=technician.id if technician else None,
        status=status,
    )
    db.add(ticket)
    db.flush()
    return ticket


def test_assigns_ticket_to_technician_with_lowest_workload(db_session):
    customer = create_user(
        db_session, "customer1", UserRole.CUSTOMER
    )
    technician1 = create_user(
        db_session, "technician1", UserRole.TECHNICIAN
    )
    technician2 = create_user(
        db_session, "technician2", UserRole.TECHNICIAN
    )

    create_ticket(
        db_session,
        customer,
        technician1,
        TicketStatus.ASSIGNED,
    )

    new_ticket = create_ticket(db_session, customer)

    assignment = assign_ticket(db_session, new_ticket)

    assert assignment is not None
    assert assignment.technician_id == technician2.id
    assert assignment.status == AssignmentStatus.PENDING
    assert new_ticket.technician_id == technician2.id
    assert new_ticket.status == TicketStatus.ASSIGNED


def test_uses_rotation_when_workloads_are_equal(db_session):
    customer = create_user(
        db_session, "customer2", UserRole.CUSTOMER
    )
    technician1 = create_user(
        db_session, "technician3", UserRole.TECHNICIAN
    )
    technician2 = create_user(
        db_session, "technician4", UserRole.TECHNICIAN
    )

    old_ticket1 = create_ticket(
        db_session, customer, status=TicketStatus.COMPLETED
    )
    old_ticket2 = create_ticket(
        db_session, customer, status=TicketStatus.COMPLETED
    )

    db_session.add_all([
        TicketAssignment(
            ticket_id=old_ticket1.id,
            technician_id=technician1.id,
            status=AssignmentStatus.COMPLETED,
            assigned_at=datetime(2026, 1, 1, 10, 0, 0),
        ),
        TicketAssignment(
            ticket_id=old_ticket2.id,
            technician_id=technician2.id,
            status=AssignmentStatus.COMPLETED,
            assigned_at=datetime(2026, 1, 2, 10, 0, 0),
        ),
    ])
    db_session.flush()

    new_ticket = create_ticket(db_session, customer)

    assignment = assign_ticket(db_session, new_ticket)

    assert assignment is not None
    assert assignment.technician_id == technician1.id


def test_does_not_assign_when_no_active_technicians(db_session):
    customer = create_user(
        db_session, "customer3", UserRole.CUSTOMER
    )

    create_user(
        db_session,
        "inactive_technician",
        UserRole.TECHNICIAN,
        is_active=False,
    )

    new_ticket = create_ticket(db_session, customer)

    assignment = assign_ticket(db_session, new_ticket)

    assert assignment is None
    assert new_ticket.technician_id is None
    assert new_ticket.status == TicketStatus.NEW


def test_does_not_assign_ticket_twice(db_session):
    customer = create_user(
        db_session, "customer4", UserRole.CUSTOMER
    )
    technician = create_user(
        db_session, "technician5", UserRole.TECHNICIAN
    )

    ticket = create_ticket(db_session, customer)

    first_assignment = assign_ticket(db_session, ticket)

    assert first_assignment is not None
    assert first_assignment.technician_id == technician.id

    second_assignment = assign_ticket(db_session, ticket)

    assert second_assignment is None

    assignments_count = (
        db_session.query(TicketAssignment)
        .filter(TicketAssignment.ticket_id == ticket.id)
        .count()
    )

    assert assignments_count == 1
    assert ticket.technician_id == technician.id
    assert ticket.status == TicketStatus.ASSIGNED