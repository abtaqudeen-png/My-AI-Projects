
from app.db.database import Base, engine
from app.models.user import User
from app.models.ticket import Ticket
from app.models.ticket_assignment import TicketAssignment

def init_db() -> None:
    """Create all database tables."""
    Base.metadata.create_all(bind=engine)


if __name__ == "__main__":
    init_db()
    print("Database tables created successfully.")
