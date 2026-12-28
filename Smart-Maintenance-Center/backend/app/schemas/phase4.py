"""Phase 4 request schemas: preventive plans, costs, parts, ML review."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.costs import CostKind
from app.models.preventive import FrequencyKind


def _strip(value):
    return value.strip() if isinstance(value, str) else value


class PreventivePlanCreate(BaseModel):
    title: str = Field(min_length=3, max_length=150)
    maintenance_type: str = Field(min_length=2, max_length=50)
    building_number: str = Field(min_length=1, max_length=50)
    apartment_number: str | None = Field(default=None, max_length=50)
    customer_id: int | None = None
    frequency_kind: FrequencyKind = FrequencyKind.MONTHLY
    interval_days: int | None = Field(default=None, ge=1, le=3650)
    next_due_at: datetime
    preferred_technician_id: int | None = None
    checklist: str | None = Field(default=None, max_length=5000)
    notes: str | None = Field(default=None, max_length=5000)
    is_active: bool = True

    model_config = ConfigDict(extra="forbid")
    _s = field_validator("title", "building_number", mode="before")(_strip)


class PreventivePlanUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=150)
    maintenance_type: str | None = Field(
        default=None, min_length=2, max_length=50
    )
    building_number: str | None = Field(
        default=None, min_length=1, max_length=50
    )
    apartment_number: str | None = Field(default=None, max_length=50)
    customer_id: int | None = None
    frequency_kind: FrequencyKind | None = None
    interval_days: int | None = Field(default=None, ge=1, le=3650)
    next_due_at: datetime | None = None
    preferred_technician_id: int | None = None
    checklist: str | None = Field(default=None, max_length=5000)
    notes: str | None = Field(default=None, max_length=5000)
    is_active: bool | None = None

    model_config = ConfigDict(extra="forbid")


class SkipRequest(BaseModel):
    reason: str = Field(min_length=3, max_length=1000)
    _s = field_validator("reason", mode="before")(_strip)


class PostponeRequest(BaseModel):
    next_due_at: datetime
    reason: str = Field(min_length=3, max_length=1000)
    _s = field_validator("reason", mode="before")(_strip)


class CostEntryCreate(BaseModel):
    kind: CostKind = CostKind.PART
    part_id: int | None = None
    description: str = Field(min_length=2, max_length=200)
    quantity: int = Field(default=1, ge=1, le=100000)
    unit_price_halalas: int = Field(ge=0)

    model_config = ConfigDict(extra="forbid")
    _s = field_validator("description", mode="before")(_strip)


class CostEntryUpdate(BaseModel):
    kind: CostKind | None = None
    part_id: int | None = None
    description: str | None = Field(
        default=None, min_length=2, max_length=200
    )
    quantity: int | None = Field(default=None, ge=1, le=100000)
    unit_price_halalas: int | None = Field(default=None, ge=0)

    model_config = ConfigDict(extra="forbid")


class CostVisibilityUpdate(BaseModel):
    visible: bool


class PartCreate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    default_price_halalas: int = Field(default=0, ge=0)
    stock_qty: int | None = Field(default=None, ge=0)
    low_stock_threshold: int | None = Field(default=None, ge=0)

    model_config = ConfigDict(extra="forbid")
    _s = field_validator("name", mode="before")(_strip)


class PartUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    default_price_halalas: int | None = Field(default=None, ge=0)
    stock_qty: int | None = Field(default=None, ge=0)
    low_stock_threshold: int | None = Field(default=None, ge=0)
    is_active: bool | None = None

    model_config = ConfigDict(extra="forbid")


class MlReviewRequest(BaseModel):
    choice: str = Field(pattern="^(accept_rules|accept_ml|other)$")
    category: str | None = Field(default=None, max_length=50)
    note: str | None = Field(default=None, max_length=1000)


class PreventiveRescheduleRequest(BaseModel):
    preferred_at: datetime
    note: str | None = Field(default=None, max_length=500)

    model_config = ConfigDict(extra="forbid")
    _s = field_validator("note", mode="before")(_strip)
