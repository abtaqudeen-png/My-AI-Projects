from app.models.user import User, UserRole
from app.core.security import hash_password


def create_user(db, username, role, is_active=True):
    user = User(
        username=username,
        full_name=username,
        hashed_password=hash_password("TestPassword123!"),
        role=role,
        is_active=is_active,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


def test_inactive_user_cannot_login(client, db_session):
    create_user(
        db_session,
        "inactiveuser",
        UserRole.CUSTOMER,
        is_active=False,
    )

    response = client.post(
        "/api/auth/login",
        json={
            "username": "inactiveuser",
            "password": "TestPassword123!",
        },
    )

    # Correct password on a disabled account: clear Arabic 403.
    assert response.status_code == 403
    assert "معطّل" in response.json()["detail"]


def test_admin_cannot_deactivate_own_account(client, db_session):
    create_user(
        db_session,
        "adminuser",
        UserRole.ADMIN,
    )

    login = client.post(
        "/api/auth/login",
        json={
            "username": "adminuser",
            "password": "TestPassword123!",
        },
    )

    token = login.json()["access_token"]

    response = client.patch(
        "/api/admin/users/1/status",
        headers={"Authorization": f"Bearer {token}"},
        json={"is_active": False},
    )

    assert response.status_code == 400


def test_admin_cannot_update_nonexistent_user(client, db_session):
    create_user(
        db_session,
        "adminuser",
        UserRole.ADMIN,
    )

    login = client.post(
        "/api/auth/login",
        json={
            "username": "adminuser",
            "password": "TestPassword123!",
        },
    )

    token = login.json()["access_token"]

    response = client.patch(
        "/api/admin/users/999/status",
        headers={"Authorization": f"Bearer {token}"},
        json={"is_active": False},
    )

    assert response.status_code == 404


def test_user_response_does_not_expose_password_hash(client, db_session):
    create_user(
        db_session,
        "adminuser",
        UserRole.ADMIN,
    )

    login = client.post(
        "/api/auth/login",
        json={
            "username": "adminuser",
            "password": "TestPassword123!",
        },
    )

    token = login.json()["access_token"]

    response = client.get(
        "/api/admin/users",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert "hashed_password" not in response.json()[0]