
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from supabase_auth.errors import AuthApiError

from app.core.supabase import (
    get_supabase_admin_client,
    get_supabase_client,
)

router = APIRouter(prefix="/api/v1/admin/auth", tags=["Admin Authentication"])


class AdminLoginRequest(BaseModel):
    identifier: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=1, max_length=256)


@router.post("/login")
def admin_login(payload: AdminLoginRequest):
    admin_client = get_supabase_admin_client()

    # Resolve username/email using the server-only database function.
    try:
        result = admin_client.rpc(
            "platform_resolve_admin_login",
            {"p_identifier": payload.identifier.strip()},
        ).execute()

        accounts = result.data or []

    except Exception:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service temporarily unavailable",
        )

    if len(accounts) != 1:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password",
        )

    account = accounts[0]

    try:
        auth_response = get_supabase_client().auth.sign_in_with_password(
            {
                "email": account["email"],
                "password": payload.password,
            }
        )
    except AuthApiError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password",
        )

    if not auth_response.user or not auth_response.session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password",
        )

    if str(auth_response.user.id) != str(account["user_id"]):
        get_supabase_client().auth.sign_out()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password",
        )

    return {
        "access_token": auth_response.session.access_token,
        "refresh_token": auth_response.session.refresh_token,
        "token_type": "bearer",
        "expires_in": auth_response.session.expires_in,
        "user": {
            "id": str(auth_response.user.id),
            "email": auth_response.user.email,
        },
    }
