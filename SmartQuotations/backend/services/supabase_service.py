import httpx
from config import SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY

TIMEOUT = 30.0

def headers(access_token):
    if not SUPABASE_URL or not SUPABASE_PUBLISHABLE_KEY:
        raise RuntimeError("Supabase configuration is incomplete")

    return {
        "apikey": SUPABASE_PUBLISHABLE_KEY,
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
    }

async def get_user(access_token):
    url = f"{SUPABASE_URL.rstrip('/')}/auth/v1/user"

    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        response = await client.get(url, headers=headers(access_token))

    if response.status_code >= 500:
        raise RuntimeError("AUTH_SERVICE_ERROR")

    if response.status_code != 200:
        return None

    return response.json()

async def get_membership(access_token, user_id, company_id):
    url = f"{SUPABASE_URL.rstrip('/')}/rest/v1/company_members"

    params = {
        "select": "user_id,company_id,role",
        "user_id": f"eq.{user_id}",
        "company_id": f"eq.{company_id}",
    }

    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        response = await client.get(
            url,
            headers=headers(access_token),
            params=params,
        )

    if response.status_code != 200:
        raise RuntimeError("MEMBERSHIP_CHECK_FAILED")

    return response.json()

async def get_company_products(access_token, company_id):
    url = f"{SUPABASE_URL.rstrip('/')}/rest/v1/products"

    params = {
        "select": "id,company_id,name,unit,description,selling_price,is_active",
        "company_id": f"eq.{company_id}",
        "is_active": "eq.true",
        "order": "name.asc",
    }

    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        response = await client.get(
            url,
            headers=headers(access_token),
            params=params,
        )

    if response.status_code != 200:
        raise RuntimeError("PRODUCTS_FETCH_FAILED")

    return response.json()
