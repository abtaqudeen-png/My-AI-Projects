from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.ai.classifier import warm_up as warm_up_ml_classifier
from app.ai.router import router as ai_router
from app.api.admin import router as admin_router
from app.api.admin import technician_router
from app.api.auth import router as auth_router
from app.api.notifications import router as notifications_router
from app.api.phase4 import admin_router as phase4_admin_router
from app.api.phase4 import customer_router, parts_router, preventive_router
from app.api.phase4 import ticket_router as ticket_cost_router
from app.api.system import router as system_router
from app.api.tickets import router as tickets_router
from app.core.config import settings
from app.db.init_db import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    warm_up_ml_classifier()  # load ML model once; failure is non-fatal
    if settings.DEMO_MODE:
        from app.db.demo_seed import seed_demo_data

        seed_demo_data()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Smart Maintenance Center API",
    lifespan=lifespan,
)

@app.middleware("http")
async def api_no_store(request: Request, call_next):
    """API data is per-user and must never be cached by browsers or
    intermediaries -- a cached list once made a fresh ticket seem to
    vanish. Attachment downloads already send the same header, so
    setting it here keeps their behavior unchanged."""
    response = await call_next(request)
    if request.url.path.startswith("/api"):
        response.headers["Cache-Control"] = "private, no-store"
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    fields = []
    for error in exc.errors():
        location = [str(part) for part in error.get("loc", []) if part != "body"]
        fields.append(".".join(location) if location else "البيانات")
    return JSONResponse(
        status_code=422,
        content={
            "detail": "بيانات غير صالحة أو ناقصة في الحقول: "
            + "، ".join(dict.fromkeys(fields)),
            "errors": jsonable_encoder(exc.errors()),
        },
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    detail = exc.detail
    if detail == "Not Found":
        detail = "المورد المطلوب غير موجود"
    elif detail == "Method Not Allowed":
        detail = "طريقة الطلب غير مسموحة لهذا المورد"
    return JSONResponse(status_code=exc.status_code, content={"detail": detail})


app.include_router(system_router, prefix="/api")
app.include_router(auth_router, prefix="/api")
app.include_router(admin_router, prefix="/api")
app.include_router(technician_router, prefix="/api")
app.include_router(tickets_router, prefix="/api")
app.include_router(notifications_router, prefix="/api")
app.include_router(ai_router, prefix="/api")
app.include_router(phase4_admin_router, prefix="/api")
app.include_router(ticket_cost_router, prefix="/api")
app.include_router(preventive_router, prefix="/api")
app.include_router(customer_router, prefix="/api")
app.include_router(parts_router, prefix="/api")


@app.get("/")
def root():
    return {
        "message": "Smart Maintenance Center API is running",
        "version": settings.APP_VERSION,
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}
