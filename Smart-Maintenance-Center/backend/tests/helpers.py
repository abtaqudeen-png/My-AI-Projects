"""Shared test factories. One precomputed hash keeps user creation fast."""

from app.core.security import hash_password
from app.models.user import User, UserRole

PASSWORD = "TestPassword123!"
_PASSWORD_HASH = hash_password(PASSWORD)


def make_user(db, username, role, is_active=True, full_name=None):
    user = User(
        username=username,
        full_name=full_name or username,
        hashed_password=_PASSWORD_HASH,
        role=role,
        is_active=is_active,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def make_admin(db, username="admin1"):
    return make_user(db, username, UserRole.ADMIN, full_name="المدير")


def make_technician(db, username="tech1", is_active=True):
    return make_user(
        db, username, UserRole.TECHNICIAN,
        is_active=is_active, full_name=f"الفني {username}",
    )


def make_customer(db, username="cust1"):
    return make_user(db, username, UserRole.CUSTOMER, full_name=f"العميل {username}")


def login(client, username, role=None, password=PASSWORD):
    payload = {"username": username, "password": password}
    if role is not None:
        payload["role"] = role
    response = client.post("/api/auth/login", json=payload)
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def ticket_payload(**overrides):
    payload = {
        "title": "تسرب مياه في الحمام",
        "description": "يوجد تسرب مياه واضح أسفل المغسلة منذ الصباح",
        "maintenance_type": "plumbing",
        "building_number": "10",
        "apartment_number": "5",
        "severity": "high",
        "priority": "normal",
    }
    payload.update(overrides)
    return payload


def create_ticket(client, customer_headers, **overrides):
    response = client.post(
        "/api/tickets", json=ticket_payload(**overrides),
        headers=customer_headers,
    )
    assert response.status_code == 201, response.text
    return response.json()
