from helpers import PASSWORD, login, make_admin, make_customer, make_technician
from app.models.user import UserRole
from helpers import make_user


def test_login_each_role_with_matching_selected_role(client, db_session):
    make_admin(db_session, "admin1")
    make_technician(db_session, "tech1")
    make_customer(db_session, "cust1")

    for username, role in [
        ("admin1", "admin"),
        ("tech1", "technician"),
        ("cust1", "customer"),
    ]:
        response = client.post(
            "/api/auth/login",
            json={"username": username, "password": PASSWORD, "role": role},
        )
        assert response.status_code == 200, response.text
        assert response.json()["user"]["role"] == role
        assert response.json()["access_token"]


def test_login_role_mismatch_after_correct_password(client, db_session):
    make_technician(db_session, "tech1")
    response = client.post(
        "/api/auth/login",
        json={"username": "tech1", "password": PASSWORD, "role": "admin"},
    )
    assert response.status_code == 403
    detail = response.json()["detail"]
    assert "الدور المختار لا يطابق" in detail
    assert "فني" in detail
    assert "access_token" not in response.json()


def test_login_role_mismatch_not_revealed_with_wrong_password(client, db_session):
    make_technician(db_session, "tech1")
    wrong_password = client.post(
        "/api/auth/login",
        json={
            "username": "tech1",
            "password": "WrongPassword123!",
            "role": "admin",
        },
    )
    unknown_user = client.post(
        "/api/auth/login",
        json={
            "username": "nosuchuser",
            "password": "WrongPassword123!",
            "role": "admin",
        },
    )
    assert wrong_password.status_code == 401
    assert unknown_user.status_code == 401
    # Identical generic message: existence of the username is not revealed.
    assert wrong_password.json()["detail"] == unknown_user.json()["detail"]
    assert "غير صحيحة" in wrong_password.json()["detail"]


def test_login_without_role_still_works_and_uppercase_role_accepted(
    client, db_session
):
    make_customer(db_session, "cust1")
    assert client.post(
        "/api/auth/login",
        json={"username": "cust1", "password": PASSWORD},
    ).status_code == 200
    assert client.post(
        "/api/auth/login",
        json={"username": "cust1", "password": PASSWORD, "role": "CUSTOMER"},
    ).status_code == 200
    assert client.post(
        "/api/auth/login",
        json={"username": "cust1", "password": PASSWORD, "role": "manager"},
    ).status_code == 422


def test_disabled_account_login_rules(client, db_session):
    make_user(
        db_session, "disabled1", UserRole.CUSTOMER, is_active=False
    )
    correct = client.post(
        "/api/auth/login",
        json={
            "username": "disabled1",
            "password": PASSWORD,
            "role": "customer",
        },
    )
    assert correct.status_code == 403
    assert "معطّل" in correct.json()["detail"]

    wrong = client.post(
        "/api/auth/login",
        json={"username": "disabled1", "password": "WrongPassword123!"},
    )
    assert wrong.status_code == 401
    assert "معطّل" not in wrong.json()["detail"]


def test_token_of_newly_disabled_user_is_rejected(client, db_session):
    user = make_customer(db_session, "cust1")
    headers = login(client, "cust1", "customer")
    assert client.get("/api/auth/me", headers=headers).status_code == 200

    user.is_active = False
    db_session.commit()

    response = client.get("/api/auth/me", headers=headers)
    assert response.status_code == 403
    assert "معطّل" in response.json()["detail"]


def test_invalid_token_rejected_with_arabic_message(client, db_session):
    response = client.get(
        "/api/auth/me", headers={"Authorization": "Bearer not-a-token"}
    )
    assert response.status_code == 401
    assert "تسجيل الدخول" in response.json()["detail"]
