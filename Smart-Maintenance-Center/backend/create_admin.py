
from getpass import getpass

from sqlalchemy.exc import IntegrityError

from app.db.database import get_db
from app.db.init_db import init_db
from app.models.user import User, UserRole
from app.core.security import hash_password


def main():
    print("\n=== Smart Maintenance Center ===")
    print("First Admin Setup\n")

    init_db()

    db_generator = get_db()
    db = next(db_generator)

    try:
        existing_admin = (
            db.query(User)
            .filter(User.role == UserRole.ADMIN)
            .first()
        )

        if existing_admin:
            print("An admin account already exists.")
            print("Setup is not allowed.")
            return

        username = input("Username: ").strip()
        full_name = input("Full name: ").strip()

        if not 3 <= len(username) <= 50:
            print("Username must be 3-50 characters.")
            return

        if not 2 <= len(full_name) <= 150:
            print("Full name must be 2-150 characters.")
            return

        password = getpass("Password: ")
        confirm_password = getpass("Confirm password: ")

        if not 12 <= len(password) <= 128:
            print("Password must be 12-128 characters.")
            return

        if password != confirm_password:
            print("Passwords do not match.")
            return

        user = User(
            username=username,
            full_name=full_name,
            hashed_password=hash_password(password),
            role=UserRole.ADMIN,
            is_active=True,
        )

        db.add(user)
        db.commit()

        print("\nAdmin account created successfully!")
        print(f"Username: {username}")
        print("Role: admin")

    except IntegrityError:
        db.rollback()
        print("Username already exists or database constraint failed.")

    except Exception:
        db.rollback()
        raise

    finally:
        db_generator.close()


if __name__ == "__main__":
    main()
