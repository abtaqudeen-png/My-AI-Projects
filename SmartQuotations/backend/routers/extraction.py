import re
import httpx
from uuid import UUID

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from services.supabase_service import (
    get_user,
    get_membership,
    get_company_products,
)
from services.ai_extraction import (
    extract_with_ai,
    validate_and_match,
)

router = APIRouter()

UUID_PATTERN = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
)

def error(status, code, message):
    return JSONResponse(
        status_code=status,
        content={
            "success": False,
            "error_code": code,
            "message": message,
        },
    )

@router.post("/smart-quotations")
async def extract_quotation(request: Request):
    try:
        body = await request.json()
    except Exception:
        return error(400, "INVALID_JSON", "صيغة الطلب غير صحيحة")

    if not isinstance(body, dict):
        return error(400, "INVALID_JSON", "صيغة الطلب غير صحيحة")

    access_token = body.get("access_token")
    company_id = body.get("company_id")
    customer_request = body.get("customer_request")
    customer_name = body.get("customer_name")

    access_token = access_token.strip() if isinstance(access_token, str) else ""
    company_id = company_id.strip().lower() if isinstance(company_id, str) else ""
    customer_request = customer_request.strip() if isinstance(customer_request, str) else ""
    customer_name = customer_name.strip()[:200] if isinstance(customer_name, str) else ""

    missing = [
        name for name, value in [
            ("access_token", access_token),
            ("company_id", company_id),
            ("customer_request", customer_request),
        ] if not value
    ]

    if missing:
        return error(
            400,
            "MISSING_FIELDS",
            "بيانات الطلب ناقصة: " + " ".join(missing),
        )

    if not UUID_PATTERN.fullmatch(company_id):
        return error(400, "INVALID_COMPANY_ID", "معرف النشاط غير صالح")

    try:
        UUID(company_id)
    except ValueError:
        return error(400, "INVALID_COMPANY_ID", "معرف النشاط غير صالح")

    if len(customer_request) > 8000:
        return error(400, "REQUEST_TOO_LONG", "نص الطلب طويل جدا (الحد الأقصى 8000 حرف)")

    try:
        user = await get_user(access_token)
    except (httpx.HTTPError, RuntimeError):
        return error(500, "AUTH_SERVICE_ERROR", "تعذر التحقق من الهوية حاليا حاول لاحقا")

    if not user or not user.get("id"):
        return error(401, "INVALID_TOKEN", "رمز الدخول غير صالح أو منتهي")

    try:
        memberships = await get_membership(
            access_token,
            user["id"],
            company_id,
        )
    except (httpx.HTTPError, RuntimeError):
        return error(500, "MEMBERSHIP_CHECK_FAILED", "تعذر التحقق من عضويتك في النشاط")

    membership = next(
        (
            m for m in memberships
            if str(m.get("user_id")) == str(user["id"])
            and str(m.get("company_id", "")).lower() == company_id
        ),
        None,
    )

    if not membership:
        return error(403, "NOT_A_MEMBER", "ليس لديك صلاحية على هذا النشاط")

    if membership.get("role") not in ["owner", "admin", "member"]:
        return error(403, "INVALID_ROLE", "صلاحيتك في هذا النشاط لا تسمح بهذه العملية")

    try:
        products = await get_company_products(access_token, company_id)
    except (httpx.HTTPError, RuntimeError):
        return error(500, "PRODUCTS_FETCH_FAILED", "تعذر جلب منتجات النشاط")

    products = [
        p for p in products
        if p.get("id")
        and str(p.get("company_id", "")).lower() == company_id
        and p.get("is_active") is True
    ]

    try:
        result = await extract_with_ai(customer_request, products)
        validated = validate_and_match(result, products)
    except Exception:
        return error(
            502,
            "AI_FAILED",
            "فشل الذكاء الاصطناعي في تحليل الطلب أو كانت استجابته غير صحيحة. حاول مرة أخرى.",
        )

    return {
        "success": True,
        "company_id": company_id,
        "customer_name": customer_name or None,
        **validated,
    }
