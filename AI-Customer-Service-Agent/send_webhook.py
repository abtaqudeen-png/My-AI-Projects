import requests

url = "https://taqtech.app.n8n.cloud/webhook-test/customer-orders"

order_data = {
    "event": "order.created",
    "order_id": 105,
    "customer_name": "Mohammed",
    "total": 450.00
}

response = requests.post(url, json=order_data)

print("Status Code:", response.status_code)
print("Server Response:", response.text)