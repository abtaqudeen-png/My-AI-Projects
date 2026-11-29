
from fastapi import Depends, FastAPI
from fastapi.security import HTTPAuthorizationCredentials

from app.core.config import get_settings
from app.core.security import bearer_scheme, get_current_user

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
)


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
    }


@app.get("/api/v1/auth/me")
def get_me(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
):
    user = get_current_user(credentials)

    return {
        "id": str(user.id),
        "email": user.email,
    }
