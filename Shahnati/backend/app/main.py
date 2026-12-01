
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials


from app.core.config import get_settings
from app.core.security import bearer_scheme, get_current_user
from app.api.v1.endpoints.admin_auth import router as admin_auth_router
from app.api.v1.endpoints.merchant_orders import router as merchant_orders_router


settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://my-ai-projects-five.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(admin_auth_router)

app.include_router(merchant_orders_router)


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
