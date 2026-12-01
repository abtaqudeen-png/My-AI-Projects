from __future__ import annotations

from decimal import Decimal
from typing import Any
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import AliasChoices, BaseModel, ConfigDict, Field, model_validator

from app.core.config import get_settings
from app.core.security import bearer_scheme, get_current_user

router = APIRouter(
    prefix="/api/v1/merchant",
    tags=["Merchant Orders and Shipments"],
)


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class OrderInput(StrictModel):
    store_id: UUID | None = None
    order_number: str | None = Field(default=None, max_length=100)
    customer_name: str | None = Field(default=None, max_length=200)
    customer_first_name: str | None = Field(default=None, max_length=100)
    customer_last_name: str | None = Field(default=None, max_length=100)
    customer_phone: str = Field(min_length=5, max_length=40)
    customer_email: str | None = Field(default=None, max_length=254)
    shipping_address: dict[str, Any]
    currency: str = Field(default="SAR", min_length=3, max_length=3)
    subtotal: Decimal = Field(default=Decimal("0"), ge=0)
    shipping_amount: Decimal = Field(
        default=Decimal("0"),
        ge=0,
        validation_alias=AliasChoices("shipping_amount", "shipping"),
    )
    tax_amount: Decimal = Field(
        default=Decimal("0"),
        ge=0,
        validation_alias=AliasChoices("tax_amount", "tax"),
    )
    discount_amount: Decimal = Field(
        default=Decimal("0"),
        ge=0,
        validation_alias=AliasChoices("discount_amount", "discount"),
    )
    total_amount: Decimal = Field(
        default=Decimal("0"),
        ge=0,
        validation_alias=AliasChoices("total_amount", "total", "value"),
    )
    cod_amount: Decimal = Field(default=Decimal("0"), ge=0)
    payment_method: str | None = Field(default=None, max_length=50)
    payment_status: str = Field(default="pending", max_length=50)
    notes: str | None = None

    @model_validator(mode="after")
    def compose_customer_name(self) -> "OrderInput":
        if not self.customer_name:
            parts = [self.customer_first_name, self.customer_last_name]
            self.customer_name = " ".join(
                part.strip() for part in parts if part and part.strip()
            ) or None
        if not self.customer_name:
            raise ValueError("اسم المستلم مطلوب")
        return self


class OrderItemInput(StrictModel):
    title: str = Field(
        min_length=1,
        max_length=250,
        validation_alias=AliasChoices("title", "product_name", "name"),
    )
    sku: str | None = Field(default=None, max_length=120)
    customs_code: str | None = Field(default=None, max_length=80)
    quantity: Decimal = Field(default=Decimal("1"), gt=0)
    unit_price: Decimal = Field(default=Decimal("0"), ge=0)
    line_total: Decimal = Field(default=Decimal("0"), ge=0)
    weight_grams: int | None = Field(default=None, ge=0)
    external_line_id: str | None = Field(default=None, max_length=200)


class ParcelInput(StrictModel):
    package_type: str | None = Field(
        default=None,
        max_length=100,
        validation_alias=AliasChoices("package_type", "packageType"),
    )
    parcel_type: str | None = Field(
        default=None,
        max_length=100,
        validation_alias=AliasChoices("parcel_type", "parcelType"),
    )
    length: Decimal | None = Field(default=None, gt=0)
    width: Decimal | None = Field(default=None, gt=0)
    height: Decimal | None = Field(default=None, gt=0)
    weight_grams: int = Field(
        default=0,
        ge=0,
        validation_alias=AliasChoices("weight_grams", "weightGrams", "weight"),
    )
    quantity: int = Field(default=1, ge=1)


class CreateOrderRequest(StrictModel):
    # Optional tenant selector for users who belong to more than one tenant.
    # The backend always validates it against the authenticated user's memberships.
    tenant_id: UUID | None = None
    order: OrderInput
    items: list[OrderItemInput] = Field(default_factory=list)
    parcels: list[ParcelInput] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_amounts(self) -> "CreateOrderRequest":
        if self.order.cod_amount > self.order.total_amount:
            raise ValueError("مبلغ الدفع عند الاستلام لا يمكن أن يتجاوز إجمالي الطلب")
        return self


class ShipmentInput(StrictModel):
    carrier_id: UUID
    service_id: UUID | None = None
    tenant_carrier_account_id: UUID | None = None
    shipping_cost: Decimal = Field(default=Decimal("0"), ge=0)
    currency: str = Field(default="SAR", min_length=3, max_length=3)
    cod_amount: Decimal = Field(default=Decimal("0"), ge=0)
    recipient_address: dict[str, Any] | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class CreateShipmentRequest(StrictModel):
    # Validated against the signed-in user's active tenant memberships.
    tenant_id: UUID | None = None
    shipment: ShipmentInput


def authenticated_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
):
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="يجب تسجيل الدخول أولاً.",
        )
    user = get_current_user(credentials)
    return user, credentials.credentials


def _user_id(user: Any) -> UUID:
    """Read the authenticated user's id from the object returned by get_current_user."""
    raw_id = None
    if isinstance(user, dict):
        raw_id = user.get("id") or user.get("user_id") or user.get("sub")
    else:
        raw_id = (
            getattr(user, "id", None)
            or getattr(user, "user_id", None)
            or getattr(user, "sub", None)
        )

    try:
        return UUID(str(raw_id))
    except (TypeError, ValueError, AttributeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="تعذر التحقق من هوية المستخدم.",
        ) from exc


def _supabase_headers(access_token: str) -> dict[str, str]:
    settings = get_settings()
    return {
        "apikey": settings.SUPABASE_ANON_KEY,
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
    }


def _resolve_tenant_id(
    user: Any,
    access_token: str,
    requested_tenant_id: UUID | None,
) -> UUID:
    """
    Resolve tenant membership using the signed-in user's JWT.
    A tenant_id sent by the browser is only a selector; it is never trusted
    unless it appears in this user's active memberships.
    """
    settings = get_settings()
    user_id = _user_id(user)
    params = {
        "select": "tenant_id",
        "user_id": f"eq.{user_id}",
        "status": "eq.active",
    }
    if requested_tenant_id:
        params["tenant_id"] = f"eq.{requested_tenant_id}"

    try:
        response = httpx.get(
            f"{settings.SUPABASE_URL.rstrip('/')}/rest/v1/tenant_memberships",
            headers=_supabase_headers(access_token),
            params=params,
            timeout=httpx.Timeout(15.0, connect=5.0),
        )
        response.raise_for_status()
        rows = response.json()
    except httpx.TimeoutException as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="انتهت مهلة التحقق من عضوية المتجر. حاول مرة أخرى.",
        ) from exc
    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="تعذر التحقق من عضوية المتجر حالياً.",
        ) from exc
    except (httpx.RequestError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="خدمة التحقق من عضوية المتجر غير متاحة مؤقتاً.",
        ) from exc

    if not isinstance(rows, list):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="استجابة غير متوقعة عند التحقق من عضوية المتجر.",
        )

    tenant_ids: list[UUID] = []
    for row in rows:
        try:
            tenant_ids.append(UUID(str(row["tenant_id"])))
        except (KeyError, TypeError, ValueError):
            continue

    if not tenant_ids:
        if requested_tenant_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="لا تملك عضوية نشطة في هذا المتجر.",
            )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="لا توجد عضوية متجر نشطة مرتبطة بحسابك.",
        )

    unique_tenant_ids = list(dict.fromkeys(tenant_ids))
    if len(unique_tenant_ids) > 1:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="حسابك مرتبط بأكثر من متجر. أرسل معرف المتجر الذي تعمل عليه.",
        )
    return unique_tenant_ids[0]


def _post_rpc(function_name: str, payload: dict[str, Any], access_token: str) -> Any:
    settings = get_settings()
    try:
        response = httpx.post(
            f"{settings.SUPABASE_URL.rstrip('/')}/rest/v1/rpc/{function_name}",
            headers=_supabase_headers(access_token),
            json=payload,
            timeout=httpx.Timeout(25.0, connect=5.0),
        )
        response.raise_for_status()
        return response.json()
    except httpx.TimeoutException as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="انتهت مهلة تنفيذ العملية. تحقق من حالة الطلب قبل إعادة المحاولة.",
        ) from exc
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code in (401, 403):
            code = status.HTTP_403_FORBIDDEN
            message = "لا تملك الصلاحيات اللازمة لتنفيذ العملية."
        elif exc.response.status_code == 404:
            code = status.HTTP_503_SERVICE_UNAVAILABLE
            message = "وظيفة قاعدة البيانات غير جاهزة. يجب مراجعة ترحيل قاعدة البيانات أولاً."
        else:
            code = status.HTTP_400_BAD_REQUEST
            message = "تعذر تنفيذ العملية. راجع البيانات والصلاحيات وإعدادات قاعدة البيانات."
        raise HTTPException(status_code=code, detail=message) from exc
    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="خدمة قاعدة البيانات غير متاحة مؤقتاً.",
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="استجابة غير متوقعة من خدمة قاعدة البيانات.",
        ) from exc


def _order_payload(order: OrderInput) -> dict[str, Any]:
    row = {
        "store_id": str(order.store_id) if order.store_id else None,
        "order_number": order.order_number,
        "customer_name": order.customer_name,
        "customer_phone": order.customer_phone,
        "customer_email": order.customer_email,
        "shipping_address": order.shipping_address,
        "currency": order.currency.upper(),
        "subtotal": str(order.subtotal),
        "shipping_amount": str(order.shipping_amount),
        "tax_amount": str(order.tax_amount),
        "discount_amount": str(order.discount_amount),
        "total_amount": str(order.total_amount),
        "cod_amount": str(order.cod_amount),
        "payment_method": order.payment_method,
        "payment_status": order.payment_status,
        "notes": order.notes,
    }
    return {key: value for key, value in row.items() if value is not None}


def _items_payload(items: list[OrderItemInput]) -> list[dict[str, Any]]:
    return [
        {
            "external_line_id": item.external_line_id,
            "title": item.title.strip(),
            "sku": item.sku,
            "quantity": str(item.quantity),
            "unit_price": str(item.unit_price),
            "line_total": str(item.line_total),
            "weight_grams": item.weight_grams,
            "metadata": {"customs_code": item.customs_code}
            if item.customs_code
            else {},
        }
        for item in items
    ]


def _parcels_payload(parcels: list[ParcelInput]) -> list[dict[str, Any]]:
    return [
        {
            "package_type": parcel.package_type,
            "parcel_type": parcel.parcel_type,
            "length": str(parcel.length) if parcel.length is not None else None,
            "width": str(parcel.width) if parcel.width is not None else None,
            "height": str(parcel.height) if parcel.height is not None else None,
            "weight_grams": parcel.weight_grams,
            "quantity": parcel.quantity,
        }
        for parcel in parcels
    ]


@router.post(
    "/orders",
    status_code=status.HTTP_201_CREATED,
    summary="Create a manual order without a shipment",
)
def create_order(
    payload: CreateOrderRequest,
    auth=Depends(authenticated_user),
):
    user, access_token = auth
    tenant_id = _resolve_tenant_id(user, access_token, payload.tenant_id)

    data = _post_rpc(
        "merchant_create_order_without_shipment",
        {
            "p_tenant_id": str(tenant_id),
            "p_order": _order_payload(payload.order),
            "p_items": _items_payload(payload.items),
            "p_parcels": _parcels_payload(payload.parcels),
        },
        access_token,
    )

    if not isinstance(data, dict) or not data.get("order_id"):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="لم تُرجع قاعدة البيانات معرف الطلب بالشكل المتوقع.",
        )

    return {
        "message": "تم حفظ الطلب بنجاح، وهو بانتظار إعداد الشحنة.",
        **data,
    }


@router.post(
    "/orders/{order_id}/shipment",
    status_code=status.HTTP_201_CREATED,
    summary="Create a shipment later for an existing order",
)
def create_shipment_for_order(
    order_id: UUID,
    payload: CreateShipmentRequest,
    auth=Depends(authenticated_user),
):
    user, access_token = auth
    tenant_id = _resolve_tenant_id(user, access_token, payload.tenant_id)

    shipment = payload.shipment
    shipment_row = {
        "carrier_id": str(shipment.carrier_id),
        "service_id": str(shipment.service_id) if shipment.service_id else None,
        "tenant_carrier_account_id": (
            str(shipment.tenant_carrier_account_id)
            if shipment.tenant_carrier_account_id
            else None
        ),
        "shipping_cost": str(shipment.shipping_cost),
        "currency": shipment.currency.upper(),
        "cod_amount": str(shipment.cod_amount),
        "recipient_address": shipment.recipient_address,
        "metadata": shipment.metadata,
    }
    shipment_row = {
        key: value for key, value in shipment_row.items() if value is not None
    }

    data = _post_rpc(
        "merchant_create_shipment_for_order",
        {
            "p_tenant_id": str(tenant_id),
            "p_order_id": str(order_id),
            "p_shipment": shipment_row,
        },
        access_token,
    )

    if not isinstance(data, dict) or not data.get("shipment_id"):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="لم تُرجع قاعدة البيانات معرف الشحنة بالشكل المتوقع.",
        )

    return {"message": "تم إنشاء الشحنة وربطها بالطلب بنجاح.", **data}
