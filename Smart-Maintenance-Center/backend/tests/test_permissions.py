from app.models.user import User, UserRole
from app.core.security import hash_password


def create_user(db, username, role):
    user = User(
        username=username,
        full_name=username,
        hashed_password=hash_password("TestPassword123!"),
        role=role,
        is_active=True,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


def get_token(client, username):
    response = client.post(
        "/api/auth/login",
        json={
            "username": username,
            "password": "TestPassword123!",
        },
    )

    return response.json()["access_token"]


def test_admin_can_access_user_list(client, db_session):
    create_user(db_session, "adminuser", UserRole.ADMIN)

    token = get_token(client, "adminuser")

    response = client.get(
        "/api/admin/users",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200


def test_customer_cannot_access_admin_routes(client, db_session):
    create_user(db_session, "customeruser", UserRole.CUSTOMER)

    token = get_token(client, "customeruser")

    response = client.get(
        "/api/admin/users",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403


def test_technician_cannot_access_admin_routes(client, db_session):
    create_user(db_session, "technicianuser", UserRole.TECHNICIAN)

    token = get_token(client, "technicianuser")

    response = client.get(
        "/api/admin/users",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403


def test_unauthenticated_user_cannot_access_admin_routes(client):
    response = client.get("/api/admin/users")

    assert response.status_code == 401