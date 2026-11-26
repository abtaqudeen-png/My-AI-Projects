
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import configuration_status
from routers.extraction import router as extraction_router

app = FastAPI(
    title="SmartQuotations API",
    description="Backend API for SmartQuotations",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://smartquotations.abtaqudeen.workers.dev",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(extraction_router)


@app.get("/")
async def root():
    return {
        "message": "SmartQuotations API is running",
        "docs": "/docs",
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.get("/health/config")
async def config_health():
    return configuration_status()
