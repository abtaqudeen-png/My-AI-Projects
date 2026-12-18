from app.models.user import User, UserRole
from app.core.security import hash_password


def create_test_user(db):
    user = User(
        username="testuser",
        full_name="Test User",
        hashed_password=hash_password("TestPassword123!"),
        role=UserRole.CUSTOMER,
        is_active=True,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


def test_login_success(client, db_session):
    create_test_user(db_session)

    response = client.post(
        "/api/auth/login",
        json={
            "username": "testuser",
            "password": "TestPassword123!",
        },
    )

    assert response.status_code == 200
    assert "access_token" in response.json()
    assert response.json()["token_type"] == "bearer"


def test_login_wrong_password(client, db_session):
    create_test_user(db_session)

    response = client.post(
        "/api/auth/login",
        json={
            "username": "testuser",
            "password": "WrongPassword123!",
        },
    )

    assert response.status_code == 401


def test_login_nonexistent_user(client):
    response = client.post(
        "/api/auth/login",
        json={
            "username": "unknownuser",
            "password": "TestPassword123!",
        },
    )

    assert response.status_code == 401


def test_get_current_user(client, db_session):
    create_test_user(db_session)

    login_response = client.post(
        "/api/auth/login",
        json={
            "username": "testuser",
            "password": "TestPassword123!",
        },
    )

    token = login_response.json()["access_token"]

    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["username"] == "testuser"
    assert response.json()["role"] == "customer"


def test_get_current_user_without_token(client):
    response = client.get("/api/auth/me")

    assert response.status_code == 401