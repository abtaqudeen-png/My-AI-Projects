from app.models.user import User, UserRole
from app.core.security import hash_password, verify_password


def create_admin(db):
    admin = User(
        username="adminuser",
        full_name="Admin User",
        hashed_password=hash_password("AdminPassword123!"),
        role=UserRole.ADMIN,
        is_active=True,
    )

    db.add(admin)
    db.commit()
    db.refresh(admin)

    return admin


def get_admin_token(client):
    response = client.post(
        "/api/auth/login",
        json={
            "username": "adminuser",
            "password": "AdminPassword123!",
            "building_number": "7",
            "apartment_number": "70",
        },
    )

    return response.json()["access_token"]


def admin_headers(client):
    token = get_admin_token(client)
    return {"Authorization": f"Bearer {token}"}


def test_admin_create_customer(client, db_session):
    create_admin(db_session)

    response = client.post(
        "/api/admin/users/customers",
        headers=admin_headers(client),
        json={
            "username": "customer1",
            "full_name": "Customer One",
            "password": "CustomerPassword123!",
            "building_number": "7",
            "apartment_number": "70",
        },
    )

    assert response.status_code == 201
    assert response.json()["role"] == "customer"


def test_admin_create_technician(client, db_session):
    create_admin(db_session)

    response = client.post(
        "/api/admin/users/technicians",
        headers=admin_headers(client),
        json={
            "username": "technician1",
            "full_name": "Technician One",
            "password": "TechnicianPassword123!",
            "building_number": "7",
            "apartment_number": "70",
        },
    )

    assert response.status_code == 201
    assert response.json()["role"] == "technician"


def test_admin_create_another_admin(client, db_session):
    create_admin(db_session)

    response = client.post(
        "/api/admin/users/admins",
        headers=admin_headers(client),
        json={
            "username": "admin2",
            "full_name": "Admin Two",
            "password": "AnotherAdminPassword123!",
            "building_number": "7",
            "apartment_number": "70",
        },
    )

    assert response.status_code == 201
    assert response.json()["role"] == "admin"


def test_admin_cannot_create_duplicate_username(client, db_session):
    create_admin(db_session)

    headers = admin_headers(client)

    payload = {
        "username": "customer1",
        "full_name": "Customer One",
        "password": "CustomerPassword123!",
            "building_number": "7",
            "apartment_number": "70",
    }

    first_response = client.post(
        "/api/admin/users/customers",
        headers=headers,
        json=payload,
    )

    second_response = client.post(
        "/api/admin/users/customers",
        headers=headers,
        json=payload,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_admin_list_users(client, db_session):
    create_admin(db_session)

    response = client.get(
        "/api/admin/users",
        headers=admin_headers(client),
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_admin_filter_users_by_role(client, db_session):
    create_admin(db_session)

    response = client.get(
        "/api/admin/users",
        params={"role": "admin"},
        headers=admin_headers(client),
    )

    assert response.status_code == 200
    assert all(user["role"] == "admin" for user in response.json())


def test_admin_deactivate_user(client, db_session):
    create_admin(db_session)

    headers = admin_headers(client)

    create_response = client.post(
        "/api/admin/users/customers",
        headers=headers,
        json={
            "username": "customer2",
            "full_name": "Customer Two",
            "password": "CustomerPassword123!",
            "building_number": "7",
            "apartment_number": "70",
        },
    )

    user_id = create_response.json()["id"]

    response = client.patch(
        f"/api/admin/users/{user_id}/status",
        headers=headers,
        json={"is_active": False},
    )

    assert response.status_code == 200
    assert response.json()["is_active"] is False


def test_admin_cannot_deactivate_last_admin(client, db_session):
    create_admin(db_session)

    response = client.patch(
        "/api/admin/users/1/status",
        headers=admin_headers(client),
        json={"is_active": False},
    )

    assert response.status_code == 400


def test_admin_reset_user_password(client, db_session):
    admin = create_admin(db_session)

    headers = admin_headers(client)

    create_response = client.post(
        "/api/admin/users/customers",
        headers=headers,
        json={
            "username": "customer3",
            "full_name": "Customer Three",
            "password": "OldPassword123!",
            "building_number": "7",
            "apartment_number": "70",
        },
    )

    user_id = create_response.json()["id"]

    response = client.patch(
        f"/api/admin/users/{user_id}/password",
        headers=headers,
        json={"new_password": "NewPassword123!"},
    )

    assert response.status_code == 200

    updated_user = (
        db_session.query(User)
        .filter(User.id == user_id)
        .first()
    )

    assert verify_password(
        "NewPassword123!",
        updated_user.hashed_password,
    )

    assert not verify_password(
        "OldPassword123!",
        updated_user.hashed_password,
    )