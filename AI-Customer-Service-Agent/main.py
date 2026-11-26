import os
import secrets
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Header, Depends
from pydantic import BaseModel, Field

load_dotenv()

API_KEY = os.getenv("API_KEY")


def verify_api_key(x_api_key: str = Header(None, alias="X-API-Key")):
    if not API_KEY or not x_api_key or not secrets.compare_digest(x_api_key, API_KEY):
        raise HTTPException(status_code=401, detail="Invalid API Key")


app = FastAPI(
    title="AI Customer Service Agent",
    description="Customer Service API",
    version="1.1.0"
)

orders = {
    105: {
        "customer_name": "Ahmed",
        "status": "Shipped",
        "tracking_number": "TRK12345"
    },
    106: {
        "customer_name": "Sara",
        "status": "Processing",
        "tracking_number": None
    }
}


class ChatRequest(BaseModel):
    customer_name: str = Field(min_length=2)
    order_id: int
    message: str = Field(min_length=3)


class OrderWebhook(BaseModel):
    event: str
    order_id: int
    customer_name: str
    total: float


@app.get("/", dependencies=[Depends(verify_api_key)])
def home():
    return {
        "message": "AI Customer Service API is running",
        "status": "success"
    }


@app.post("/chat", dependencies=[Depends(verify_api_key)])
def chat(request: ChatRequest):
    return {
        "customer_name": request.customer_name,
        "order_id": request.order_id,
        "customer_message": request.message,
        "agent_response": "Thank you! We received your message."
    }


@app.get("/orders/{order_id}", dependencies=[Depends(verify_api_key)])
def get_order(order_id: int):
    order = orders.get(order_id)

    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")

    return {
        "order_id": order_id,
        "order_details": order
    }


@app.post("/webhook/orders", dependencies=[Depends(verify_api_key)])
def receive_order_webhook(data: OrderWebhook):
    return {
        "status": "success",
        "message": "Webhook received successfully",
        "event": data.event,
        "order_id": data.order_id,
        "customer_name": data.customer_name,
        "total": data.total
    }