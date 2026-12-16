from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime, timezone

app = FastAPI(
    title="MADAR API",
    description="API تأسيسية لمنصة مَدار لذكاء التجارة — بيانات تجريبية",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {"app": "MADAR API", "version": "0.1.0", "mode": "demo"}

@app.get("/health")
def health():
    return {"status": "ok", "app": "MADAR API", "timestamp": datetime.now(timezone.utc).isoformat()}

@app.get("/api/dashboard/summary")
def dashboard_summary():
    return {
        "visitors": "24,892",
        "impressions": "86,420",
        "click_rate": "8.42%",
        "attributed_sales": "31,850 SAR",
        "data_mode": "demo",
    }

@app.get("/api/stores")
def list_stores():
    return [
        {"id": "demo-store-1", "name": "متجر نوفا", "domain": "nova-store.sa", "platform": "salla", "status": "connected"},
        {"id": "demo-store-2", "name": "عالم العطور", "domain": "perfume-world.com", "platform": "zid", "status": "connected"},
    ]

@app.get("/api/notifications")
def list_notifications():
    return [
        {"id": "demo-notice-1", "name": "إشعار مشتريات حديثة", "kind": "social_proof", "status": "active"},
        {"id": "demo-notice-2", "name": "نافذة خصم للزوار الجدد", "kind": "promotion", "status": "active"},
    ]

@app.get("/api/campaigns")
def list_campaigns():
    return [
        {"id": "demo-campaign-1", "name": "عرض نهاية الأسبوع", "channel": "onsite_popup", "status": "active"},
        {"id": "demo-campaign-2", "name": "تذكير السلة المتروكة", "channel": "whatsapp", "status": "draft"},
    ]
