
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.auth import router as auth_router
from app.core.config import settings
from app.db.init_db import init_db
from app.api.admin import router as admin_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Smart Maintenance Center API",
    lifespan=lifespan,
)

app.include_router(
    auth_router,
    prefix="/api",
)
app.include_router(admin_router, prefix="/api")

@app.get("/")
def root():
    return {
        "message": "Smart Maintenance Center API is running",
        "version": settings.APP_VERSION,
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}
