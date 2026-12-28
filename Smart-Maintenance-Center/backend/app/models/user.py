
import enum

from sqlalchemy import Boolean, Column, DateTime, Enum, Integer, String, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.database import Base


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    TECHNICIAN = "technician"
    CUSTOMER = "customer"


class TechnicianAvailability(str, enum.Enum):
    AVAILABLE = "available"
    BUSY = "busy"
    ON_LEAVE = "on_leave"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

    username = Column(
        String(50),
        unique=True,
        index=True,
        nullable=False,
    )

    full_name = Column(String(150), nullable=False)

    hashed_password = Column(String(255), nullable=False)

    role = Column(
        Enum(UserRole, native_enum=False),
        nullable=False,
        default=UserRole.CUSTOMER,
    )

    is_active = Column(Boolean, default=True, nullable=False)

    # Residence data entered by the admin when creating a customer
    # account; ticket creation reads it from here, never from the
    # customer's request. Null for admins/technicians and legacy rows.
    building_number = Column(String(50), nullable=True)
    apartment_number = Column(String(50), nullable=True)

    # Self-service profile (customer smoothness): phone is editable by
    # the account owner; building/apartment above stay admin-set.
    phone = Column(String(20), nullable=True)
    # Notification preferences (columns, default on). They only ever
    # suppress non-critical notifications to a *customer* recipient;
    # see notification_service for the category mapping and the
    # always-delivered critical/safety/SLA exceptions.
    notify_ticket_updates = Column(Boolean, nullable=False, default=True)
    notify_comments = Column(Boolean, nullable=False, default=True)
    notify_preventive = Column(Boolean, nullable=False, default=True)

    # Technician profile (Phase 3). JSON-encoded lists in Text columns
    # keep this portable across SQLite/Postgres with no extra deps.
    # Empty specialties = generalist (eligible for every type);
    # empty zones = covers every building; empty work_days or null
    # hours = no schedule restriction. Legacy/demo rows therefore
    # keep working with no restriction.
    specialties = Column(Text, nullable=True)
    zones = Column(Text, nullable=True)
    work_days = Column(Text, nullable=True)  # JSON list, Mon=0 .. Sun=6
    work_start = Column(String(5), nullable=True)  # "HH:MM" local
    work_end = Column(String(5), nullable=True)  # "HH:MM" local
    availability = Column(
        Enum(TechnicianAvailability, native_enum=False),
        nullable=False,
        default=TechnicianAvailability.AVAILABLE,
    )
    max_open_tickets = Column(Integer, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    created_tickets = relationship(
        "Ticket",
        foreign_keys="Ticket.customer_id",
        back_populates="customer",
    )

    ticket_assignments = relationship(
    "TicketAssignment",
    back_populates="technician",
)

    assigned_tickets = relationship(
        "Ticket",
        foreign_keys="Ticket.technician_id",
        back_populates="technician",
    )

    notifications = relationship(
        "Notification",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    ticket_history_events = relationship(
        "TicketHistory",
        back_populates="actor",
    )
